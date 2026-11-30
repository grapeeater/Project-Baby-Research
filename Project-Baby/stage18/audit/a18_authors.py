"""What each Stage XVIII world author was given, opened, ran and saw, from its transcript.

py -3.12 stage18/audit/a18_authors.py      writes out_authors.txt
"""
import json
import re
from pathlib import Path

from a18_common import HERE, ROOT

BASE = Path.home() / ".claude" / "projects" / "C--Users-jdman" / "e5987a5c-6f95-4ef8-90d5-071ae98b0efa" / "subagents"
AGENTS = ("agent-a2cf21df5fd482292", "agent-a73e44403997d5ec0", "agent-ab8ce934ffb4f5e24", "agent-ac27d7dbe4767f78f")
PROJECT = re.compile(r"stage\d+b?[\\/.][\w\\/.]+|accounting\.py|\bgit (log|show|diff|blame)\b")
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
    brief = (ROOT / "stage18" / "AUTHOR_BRIEF.md").read_text(encoding="utf-8")
    body = brief.split("\n", 2)[2].strip()          # after the title line
    out = []
    for agent in AGENTS:
        rows = [json.loads(x) for x in open(BASE / f"{agent}.jsonl", encoding="utf-8")]
        first = next(b["text"] for r in rows if r.get("type") == "user" for b in blocks(r) if b.get("type") == "text")
        files = re.findall(r"stage18/sealed/(p\d)\.py", first.replace("\\", "/"))
        mine = sorted(set(files))
        same = body.split("Files to write:")[0].strip() in first.replace("\r\n", "\n")
        out.append(f"== {agent}: files {mine}; brief text found verbatim in the prompt: {same}; first {rows[0].get('timestamp')} last {rows[-1].get('timestamp')}")
        calls, paths, checks, seen_other, seen_code, seen_numbers, tracebacks = 0, set(), 0, [], 0, 0, []
        ids = {}
        for r in rows:
            for b in blocks(r):
                if b.get("type") == "tool_use":
                    calls += 1
                    inp = b.get("input", {})
                    ids[b["id"]] = (b["name"], json.dumps(inp)[:200])
                    for k in ("file_path", "path", "notebook_path"):
                        if inp.get(k):
                            paths.add((b["name"], str(inp[k]).replace("\\", "/")))
                    cmd = str(inp.get("command", "")) + str(inp.get("pattern", ""))
                    checks += "stage18.eligibility check" in cmd
                    for hit in PROJECT.findall(cmd.replace("\\", "/")):
                        pass
                    for m in re.finditer(r"(stage\d+b?[\\/][\w\\/.]+|git (?:log|show|diff|blame)|import stage\w+|from stage\w+)", cmd):
                        paths.add((b["name"] + " command", m.group(1).replace("\\", "/")))
                if b.get("type") == "tool_result":
                    t = text_of(b)
                    name = ids.get(b.get("tool_use_id"), ("?", ""))
                    others = {p for p in re.findall(r"\bp[1-8]\b", t)} - set(mine)
                    code = bool(WORLD_CODE.search(t))
                    if "Traceback" in t:
                        tracebacks.append(sorted(set(re.findall(r"(stage\d+b?[\\/]\w+\.py)", t.replace("\\\\", "/")))))
                    if "closest_overlap" in t or "closest_lock_overlap" in t:
                        seen_numbers += 1
                    if code and name[0] not in ("Read", "Write", "Edit"):
                        seen_code += 1
                        seen_other.append((name[0], name[1][:120], sorted(others), len(t)))
        out.append(f"   tool calls {calls}; eligibility checks run {checks}; results showing overlap numbers {seen_numbers}")
        out.append("   files and project modules named in calls: " + "; ".join(sorted(f"{a}: {b}" for a, b in paths)))
        out.append(f"   tracebacks naming project files: {tracebacks}")
        out.append(f"   results (not its own Read/Write) that contain world-like code: {seen_code}")
        for s in seen_other:
            out.append(f"      {s}")
        last = [b["text"] for r in rows if r.get("type") == "assistant" for b in blocks(r) if b.get("type") == "text"]
        out.append(f"   final reply: {last[-1][:300]!r}" if last else "   no final text")
    text = "\n".join(out)
    print(text)
    open(HERE / "out_authors.txt", "w", encoding="utf-8").write(text + "\n")


if __name__ == "__main__":
    main()
