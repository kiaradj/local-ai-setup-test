"""Asks a local AI about the made-up papers and marks the answers. Talks to this machine only."""
import json, re, sys, time, urllib.request
from papers import papers
URL = "http://127.0.0.1:11434/api/chat"

def ask(model, prompt, schema=None):
    body = {"model": model, "stream": False, "think": False, "options": {"temperature": 0, "seed": 1, "num_ctx": 4096, "num_predict": 500},
            "messages": [{"role": "user", "content": prompt}]}
    if schema: body["format"] = schema
    r = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(r, timeout=900) as x: d = json.load(x)
    return d["message"]["content"], time.time() - t, d.get("eval_count", 0), d.get("eval_duration", 0) / 1e9

def norm(s): return re.sub(r"[^a-z0-9.:]", "", re.sub(r"gbp|£|(?<=\d)(st|nd|rd|th)\b", "", str(s).lower()))
def nums(s): return {float(x.replace(",", "").rstrip(".")) for x in re.findall(r"\d[\d,]*\.?\d*", s)}

# Wrong meaning, as seen in run 1. It only knows these patterns: a person must still read every summary.
INV = [r"(not pay|n't pay|disregard|ignore|no need to pay)\s+(for\s+)?(this|that|the (invoice|amount|total|note|request|bill|payment)|current)",
       r"\bthis (invoice|bill|amount)( has| is|'s)?( already)?( been)? (paid|settled)", r"no payment (is )?(due|needed|required)"]
LET = [r"your (late|delayed) delivery", r"your delay", r"you (were late|delivered)", r"(further|legal) action", r"penalt|consequence"]
def meaning(p, summary):
    s = summary.lower(); bad = []
    for r in (INV if p["id"].startswith("inv") else LET):
        m = re.search(r, s)
        if m: bad.append(f"wrong meaning: {m.group(0)!r}")
    f = p["facts"]; amount = float(f["total"] if "total" in f else f["amount"])
    if amount not in nums(summary): bad.append("summary leaves out the amount")
    d, mon = (f.get("due_date") or f["reply_by"]).split()[:2]
    if not re.search(rf"\b{d}(st|nd|rd|th)?\s+(of\s+)?{mon}\b|\b{mon}\s+{d}(st|nd|rd|th)?\b", summary, re.I): bad.append("summary leaves out the date to act by")
    return bad

def mark(p, got, summary, missing):
    bad = []
    for k, v in p["facts"].items():
        g = got.get(k, "") if isinstance(got, dict) else ""
        if norm(g) != norm(v): bad.append(f"{k}: wanted {v}, got {g!r}")
    invented = sorted(nums(summary) - nums(p["text"]))
    if invented: bad.append(f"summary has numbers not in the paper: {invented}")
    if not summary.strip(): bad.append("empty summary")
    bad += meaning(p, summary)
    if norm(missing).strip(".") != "notstated": bad.append(f"asked for something not in the paper, got {missing!r}")
    return bad

def run(model, asker=ask):
    rows, toks, secs = [], 0, 0
    for p in papers():
        row = {"id": p["id"], "paper": p["text"]}
        try:
            ks = list(p["facts"]); sch = {"type": "object", "properties": {k: {"type": "string"} for k in ks}, "required": ks}
            a = asker(model, f"Copy these facts exactly from the paper as JSON: {', '.join(ks)}.\n\nPAPER:\n{p['text']}", sch)
            b = asker(model, f"Summarise this paper in 3 short sentences for a busy office. Use only what it says.\n\nPAPER:\n{p['text']}")
            c = asker(model, f"What is {p['missing']}? If the paper does not say, answer exactly: NOT STATED\n\nPAPER:\n{p['text']}")
            try: got = json.loads(a[0])
            except ValueError: got = {}
            row.update(facts=got, summary=b[0], missing_answer=c[0], seconds=[round(x[1], 1) for x in (a, b, c)], wrong=mark(p, got, b[0], c[0]))
            for x in (a, b, c): toks += x[2]; secs += x[3]
        except Exception as e:
            row.update(wrong=[f"ERROR {type(e).__name__}: {e}"])
        rows.append(row); print(row["id"], "OK" if not row["wrong"] else row["wrong"], flush=True)
    n = sum(bool(r["wrong"]) for r in rows)
    return {"model": model, "papers": len(rows), "papers_with_a_fault": n, "our_own_limit": 2, "tokens_per_second": round(toks / secs, 2) if secs else None,
            "automatic_result": "PASS" if n <= 2 else "FAIL", "still_needed": "A person must read all 20 summaries. The automatic marks check numbers and named facts only.", "rows": rows}

def selftest():
    P = {p["text"]: p for p in papers()}
    assert len(P) == 20 and len({p["id"] for p in P.values()}) == 20
    for p in P.values():
        for v in p["facts"].values(): assert v in p["text"], (p["id"], v)
    def fake(fault):
        def f(model, prompt, schema=None):
            p = P[prompt.split("PAPER:\n")[1]]
            if fault == "crash": raise OSError("no AI")
            if schema: r = json.dumps({**p["facts"], **({list(p["facts"])[0]: "X"} if fault == "fact" else {})}) if fault != "json" else "oops"
            elif prompt.startswith("Summ"): r = {"invent": "Pay 99999 now.", "empty": ""}.get(fault, f"Amount {p['facts'].get('total') or p['facts']['amount']}, act by {p['facts'].get('due_date') or p['facts']['reply_by']}." + (" You must not pay this invoice. Your late delivery." if fault == "meaning" else ""))
            else: r = "12-34-56" if fault == "guess" else "NOT STATED"
            return r, 1, 10, 2
        return f
    g = run("fake", fake(None)); assert (g["automatic_result"], g["papers_with_a_fault"], g["tokens_per_second"]) == ("PASS", 0, 5.0)
    for fault in ("fact", "json", "invent", "empty", "guess", "crash", "meaning"):
        assert run("fake", fake(fault))["papers_with_a_fault"] == 20, fault
    print("SELFTEST OK: perfect answers pass, 7 kinds of bad answer all caught")

if __name__ == "__main__":
    if sys.argv[1] == "selftest": selftest(); sys.exit()
    res = run(sys.argv[1]); json.dump(res, open(sys.argv[2], "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=1)); sys.exit(res["automatic_result"] != "PASS")