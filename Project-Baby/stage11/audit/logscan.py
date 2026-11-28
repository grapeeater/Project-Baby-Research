import json, sys
keys = ("stage11.study", "study final", "stage11/results", "stage11\results", "study.py final")
n = 0
for line in open(sys.argv[1], encoding="utf-8"):
    try:
        d = json.loads(line)
    except Exception:
        continue
    c = (d.get("message") or {}).get("content")
    if not isinstance(c, list):
        continue
    for part in c:
        if isinstance(part, dict) and part.get("type") == "tool_use":
            cmd = str((part.get("input") or {}).get("command", ""))
            if any(k in cmd for k in keys):
                n += 1
                print(d.get("timestamp"), "|", cmd[:260].replace("\n", " // "))
print("matches", n)
