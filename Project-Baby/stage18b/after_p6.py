"""Written after the formal run: what happened in the lifetime that failed P6. Reads the saved
record and the worlds; no learner. Describes only; changes no row.

py -3.12 -m stage18b.after_p6
"""
from stage18.run import scene_for
from stage18b import study
from stage18b.facts import Truth, is_false, unpack


def main():
    record = study.load(study.HERE / "results")
    for row in record["rows"]:
        if row["arm"] != "new" or row["seed"] != 99006 or row["key"] != ["q7", "q8", "q9", "q10"]:
            continue
        worlds, labels, _, _ = study.four(row["source"], row["key"], row["seed"])
        a, d = Truth(worlds[0]), Truth(worlds[3])
        changes = unpack([c for v in row["visits"] for c in v["established"]])
        at = 0
        for number, visit in enumerate(row["visits"]):
            wrong = []
            for index in range(len(visit["logs"])):
                kept = next(changes)
                bad = [f for f in kept.get("0", ()) if is_false(a, f)]
                if bad and not wrong:
                    wrong = [(index, f) for f in bad]
                at += 1
            acted = visit["acted"]
            print(f"visit {number} in {labels[visit['world']]}: success {sum(visit['success'])}"
                  f"/{len(visit['success'])}, first 20 {sum(visit['success'][:20])}/20, acted from"
                  f" {sorted(set(map(str, acted)))} (memory 0 in {acted.count(0)}), memories"
                  f" {visit['memories']}")
            for index, fact in wrong:
                print(f"   false for A in memory 0 from task {index}: {fact}; true in D:"
                      f" {not is_false(d, fact)}")
        kept = None
        for kept in unpack([c for v in row["visits"] for c in v["established"]]):
            pass
        laws = {}
        for fact in kept["0"]:
            if fact[0] == "c":
                laws.setdefault(fact[1], []).append(fact)
        for law, facts in sorted(laws.items()):
            print(f"memory 0 at the end, law {law}: {len(facts)} established choice rules, false"
                  f" for A {sum(is_false(a, f) for f in facts)}, false for D"
                  f" {sum(is_false(d, f) for f in facts)}")
    new = [r for r in record["rows"] if r["arm"] == "new"]
    same = sum(r["visits"][4]["acted"].count(0) > 60 for r in new)
    print(f"\nlifetimes that acted from A's memory in most of D: {same} of {len(new)}")


if __name__ == "__main__":
    main()
