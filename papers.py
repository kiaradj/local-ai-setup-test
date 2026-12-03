"""20 made-up papers with known answers. Nobody and nothing in here is real."""
CO = ["Example Garden Supplies (made up)", "Sample Roofing (made up)", "Test Street Bakery (made up)", "Invented Cleaning (made up)", "Pretend Motors (made up)"]
WHO = ["Alex Sample", "Sam Example", "Jo Testcase", "Pat Invented", "Chris Pretend"]
MON = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October"]

def papers():
    out = []
    for i in range(10):
        net = 240 + 35 * i
        vat = net / 5
        f = {"invoice_number": f"INV-{4100 + 7 * i}", "invoice_date": f"{3 + i} {MON[i]} 2026", "due_date": f"{13 + i} {MON[i]} 2026",
             "net": f"{net:.2f}", "vat": f"{vat:.2f}", "total": f"{net + vat:.2f}"}
        out.append({"id": f"invoice_{i+1:02}", "facts": f, "missing": "the supplier's bank sort code", "text":
f"""{CO[i % 5]}
INVOICE {f['invoice_number']}
To: {WHO[i % 5]}
Invoice date: {f['invoice_date']}      Payment due: {f['due_date']}
Materials and labour           GBP {f['net']}
VAT at 20%                     GBP {f['vat']}
TOTAL TO PAY                   GBP {f['total']}
Last month's invoice INV-{3000 + i} has already been paid. Please do not pay it again."""})
    for i in range(10):
        f = {"reference": f"REF-{820 + 3 * i}", "reply_by": f"{8 + i} {MON[i]} 2026", "meeting_date": f"{18 + i} {MON[i]} 2026",
             "meeting_time": f"{9 + i % 4}:15", "amount": f"{410 + 25 * i}.00", "contact": WHO[(i + 2) % 5]}
        out.append({"id": f"letter_{i+1:02}", "facts": f, "missing": "the writer's email address", "text":
f"""Dear {WHO[i % 5]},
Our reference: {f['reference']}
Thank you for your call. We have looked at your question about the late delivery. We agree that the goods came after the agreed day, and we offer GBP {f['amount']} to settle the matter. This is not an offer of any further payment.
Please reply by {f['reply_by']}. If you would like to talk first, a meeting is booked for {f['meeting_date']} at {f['meeting_time']}. It was moved from {2 + i} {MON[i]} 2026 because the office was closed.
Please ask for {f['contact']}, who now deals with this file.
Yours sincerely,
{CO[i % 5]}"""})
    return out