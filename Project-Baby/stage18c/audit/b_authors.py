"""What each Stage XVIII-b world author was given, opened, ran and saw, from its transcript.
Prints counts and names only (no world text).

py -3.12 stage18c/audit/b_authors.py      writes out_b_authors.txt
"""
import json
import re
from pathlib import Path

from b_common import HERE, ROOT

BASE = Path.home() / ".claude" / "projects" / "C--Users-jdman" / "e5987a5c-6f95-4ef8-90d5-071ae98b0efa" / "subagents"
WORLD_CODE = re.compile(r"def (requires|locks|right)\(")


def blocks(msg):
    c = msg.get("message", {}).get("content")
    if isinstance(c, str):
        return [dict(type="text", text=c)]
    return c or []


def text_of(block):
    c = block.get("content")
    if isinstance(c, str):
        return c
    return "\n".join(x.get("text", "") for x in (c or []) if isinstance(x, dict))


def main():
    brief = (ROOT / "stage18b" / "AUTHOR_BRIEF.md").read_text(encoding="utf-8").replace("\r\n", "\n")
    body = brief.split("\n", 2)[2].strip()
    out = []
    for path in sorted(BASE.glob("agent-*.jsonl")):
        rows = [json.loads(x) for x in open(path, encoding="utf-8")]
        first = next((b["text"] for r in rows if r.get("type") == "user" for b in blocks(r) if b.get("type") == "text"), "")
        mine = sorted(set(re.findall(r"stage18b/sealed/(q\d+)\.py", first.replace("\\", "/"))))
        if not mine:
            continue
        head = body.split("\n\n")[1].strip()
        paras = [p.strip() for p in body.split("\n\n") if len(p.strip()) > 80]
        found = sum(p in first.replace("\r\n", "\n") for p in paras)
        calls, paths, checks, refused, other_world, code_seen, tb = 0, set(), 0, 0, set(), 0, []
        ids = {}
        for r in rows:
            for b in blocks(r):
                if b.get("type") == "tool_use":
                    calls += 1
                    inp = b.get("input", {})
                    ids[b["id"]] = b["name"]
                    for k in ("file_path", "path"):
                        if inp.get(k):
                            paths.add(b["name"] + ":" + str(inp[k]).replace("\\", "/").split("Project-Baby/")[-1])
                    cmd = str(inp.get("command", "")) + str(inp.get("pattern", ""))
                    checks += "eligibility" in cmd
                    for m in re.finditer(r"(stage\d+b?[\/.][\w\/.]+|git (?:log|show|diff|blame|status)|\bls\b|\bdir\b|Get-ChildItem|tasklist|Get-Process|\bps\b)", cmd):
                        paths.add("cmd:" + m.group(1).replace("\\", "/"))
                    other_world |= set(re.findall(r"\bq\d+\b", cmd)) - set(mine)
                if b.get("type") == "tool_result":
                    t = text_of(b)
                    name = ids.get(b.get("tool_use_id"), "?")
                    refused += "denied" in t.lower() or "permission" in t.lower() and "not" in t.lower()
                    other_world |= set(re.findall(r"\bq\d+\b", t)) - set(mine)
                    if "Traceback" in t:
                        tb.append(sorted(set(re.findall(r"(stage\d+b?[\/]+\w+\.py)", t.replace("\\\\", "/")))))
                    if WORLD_CODE.search(t) and name not in ("Read", "Write", "Edit"):
                        code_seen += 1
        out.append(f"{path.stem} {mine}: brief paragraphs found verbatim {found} of {len(paras)}; first {rows[0].get('timestamp')} last {rows[-1].get('timestamp')}")
        out.append(f"   tool calls {calls}; eligibility checks {checks}; results mentioning a refusal {refused}; other fresh worlds named in calls or results: {sorted(other_world)}")
        out.append("   named: " + "; ".join(sorted(paths)))
        out.append(f"   tracebacks naming project files: {tb}; shell results containing world-like code: {code_seen}")
    text = "\n".join(out)
    print(text)
    open(HERE / "out_b_authors.txt", "w", encoding="utf-8").write(text + "\n")


main()
