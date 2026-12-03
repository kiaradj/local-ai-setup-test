# on: Windows writes every allowed connection, with the program name, into its own log. report: list those of the two programs.
param([string]$do,[string]$out="traffic.csv")
$ErrorActionPreference='Stop'; $sub='{0CCE9226-69AE-11D9-BED3-505054503030}'
if($do -eq 'on'){ wevtutil sl Security /ms:1073741824; auditpol /set "/subcategory:$sub" /success:enable /failure:enable; if($LASTEXITCODE){throw 'could not start the traffic log'}; exit 0 }
$all=@(Get-WinEvent -FilterHashtable @{LogName='Security';Id=5156} -ErrorAction SilentlyContinue)
if(-not $all.Count){ throw 'Traffic log is empty: the check did NOT work, so it proves nothing' }
$dns=@{}; Get-DnsClientCache -ErrorAction SilentlyContinue | Where-Object Data | ForEach-Object { $dns[$_.Data]=$_.Entry }
$mine=foreach($e in $all){ $d=@{}; ([xml]$e.ToXml()).Event.EventData.Data | ForEach-Object { $d[$_.Name]=$_.'#text' }
  if($d.Application -match 'ollama|anythingllm' -and $d.DestAddress -notmatch '^(127\.|::1$|0\.0\.0\.0|::$)'){ [pscustomobject]@{time=$e.TimeCreated.ToString('s');program=(Split-Path $d.Application -Leaf);to=$d.DestAddress;port=$d.DestPort;name=$dns[$d.DestAddress]} } }
"Connections seen on the whole machine: $($all.Count). Outside connections by our two programs: $(@($mine).Count)"
"NOTE: a short look only. It cannot show a program is silent over days, and web names may be blank."
if($mine){ $mine | Export-Csv $out -NoTypeInformation; $mine | Group-Object program,to,port,name | Select-Object Count,Name | Format-Table -AutoSize } else { 'none seen' | Set-Content $out }