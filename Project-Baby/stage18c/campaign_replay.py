"""Resume independent action replay for completed development parts without using the learner."""
import argparse
import gzip
import json
from pathlib import Path

from stage18b import study


def read_record(path):
    with gzip.open(path, "rt") as handle:
        return json.load(handle)


def replay(parts, output, repeat_parts):
    recorded = [json.loads(line) for line in output.read_text().splitlines()] if output.exists() else []
    completed = {row["case"] for row in recorded}
    selected = sorted(parts.glob("*.json.gz"))
    for path in selected:
        if path.name in completed:
            continue
        row = read_record(path)
        tasks, questions, wrong = study.check_row(row)
        item = dict(case=path.name, tasks=tasks, questions=questions, disagreements=wrong,
                    bytes=row["bytes"])
        if row.get("kind"):
            trace = study.knowledge_of(row)
            item.update(false_tasks=sum(count > 0 for count in trace["established"]),
                        most_false=max(trace["established"]),
                        facts_at_end=trace["facts_established"][-1])
        with output.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(item) + "\n")
        recorded.append(item)
        if len(recorded) % 20 == 0:
            print(f"Replayed {len(recorded)} completed development parts", flush=True)

    repeated = {}
    for path in sorted(repeat_parts.glob("*.json.gz")):
        original = parts / path.name
        if original.is_file():
            left, right = read_record(original), read_record(path)
            repeated[path.name] = {
                "primary_bytes": left.pop("bytes"),
                "repeat_bytes": right.pop("bytes"),
                "same": left == right,
            }
    summary = {key: sum(row[key] for row in recorded)
               for key in ("tasks", "questions", "disagreements")}
    summary.update(parts=len(recorded), peak_bytes=max((row["bytes"] for row in recorded), default=0),
                   same=sum(case["same"] for case in repeated.values()), repeats=repeated,
                   switching_faults=[row for row in recorded if row.get("false_tasks", 0)])
    print(json.dumps(summary, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parts", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("repeat_parts", type=Path)
    args = parser.parse_args()
    replay(args.parts, args.output, args.repeat_parts)


if __name__ == "__main__":
    main()
