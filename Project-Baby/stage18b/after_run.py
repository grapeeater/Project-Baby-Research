"""Written after the formal run, to describe it. Reads the saved record and the worlds; no learner.
Nothing here is a registered measure or changes any row.

py -3.12 -m stage18b.after_run
"""
from concurrent.futures import ProcessPoolExecutor

from stage12.learner import TUPLES
from stage18.run import scene_for
from stage18b import measure, study
from stage18b.facts import Truth, is_false, unpack


def describe(row, worlds, labels):
    """Every fact that was ever false in established knowledge: when, in which memory, for how
    long, and the tasks around its arrival."""
    kind = row.get("kind")
    changes = unpack([c for v in row["visits"] for c in v["established"]])
    visited, truths, found, at = [], [], {}, 0
    for number, visit in enumerate(row["visits"]):
        w = visit["world"]
        if w not in visited:
            visited.append(w)
            truths = [Truth(worlds[i]) for i in visited]
        for index in range(len(visit["logs"])):
            kept = next(changes)
            for name, facts in kept.items():
                counts = [sum(is_false(t, f) for f in facts) for t in truths]
                best = counts.index(min(counts))
                if counts[best]:
                    for fact in facts:
                        if is_false(truths[best], fact):
                            key = name, fact
                            found.setdefault(key, dict(first=(at, number, index, w), tasks=0,
                                                       owner=visited[best]))
                            found[key]["tasks"] += 1
            at += 1
    return found, at


def show(row):
    worlds, labels, twins, twin_labels = study.four(row["source"], row["key"], row["seed"])
    if "kind" in row:
        worlds, labels = twins, twin_labels
    found, total = describe(row, worlds, labels)
    if not found:
        return []
    out = [f"{row.get('kind', 'lifetime')} {'+'.join(row['key'])} seed {row['seed']}:"
           f" {total} tasks"]
    every = [(v["world"], a) for v in row["visits"] for a in v["acted"]]
    success = [s for v in row["visits"] for s in v["success"]]
    for (name, fact), info in found.items():
        at, number, index, w = info["first"]
        named = {"c": "choice rule", "ry": "prerequisite (is one)", "rn": "prerequisite (is not)",
                 "rs": "one-of prerequisite", "ly": "lock (does)", "ln": "lock (does not)",
                 "ls": "one-of lock"}[fact[0]]
        detail = ""
        if fact[0] in ("ry", "rn", "ly", "ln"):
            detail = f" {TUPLES[fact[1] // 64]} with {TUPLES[fact[1] % 64]}"
        elsewhere = [labels[i] for i, rules in enumerate(worlds[:3])
                     if not is_false(Truth(rules), fact)]
        out.append(f"  memory {name}: {named}{detail}; first at task {at} (visit {number} in"
                   f" {labels[w]}, task {index}), held false for {info['tasks']} tasks to the"
                   f" {'end' if at + info['tasks'] >= total else 'point it was removed'};"
                   f" memory judged to be {labels[info['owner']]}; true in {elsewhere}")
        window = range(max(0, at - 14), min(total, at + 1))
        out.append("    tasks before it: " + " ".join(
            f"{labels[every[i][0]]}/m{every[i][1]}{'' if success[i] else '*'}" for i in window))
    return out


def main():
    record = study.load(study.HERE / "results")
    rows = [r for r in record["rows"] if r["arm"] == "new"] + record["switched"]
    with ProcessPoolExecutor(max_workers=6) as pool:
        for lines in pool.map(show, rows):
            if lines:
                print("\n".join(lines))
    new = measure.by_arm(record["rows"], "new")
    print("\nP6's other half, per lifetime: established knowledge alone under 90% in",
          sum(any(e["share"] < 0.9 for v in r["visits"] for e in v.get("core_exams", {}).values())
              for r in new), "of", len(new))


if __name__ == "__main__":
    main()
