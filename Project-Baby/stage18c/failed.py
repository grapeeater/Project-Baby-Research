"""The exact lifetime that failed Stage XVIII-b's P6, run for both learners on the same tasks and
judged by Stage XVIII-b's own measures. Development only: these worlds are used.

py -3.12 -m stage18c.failed
"""
import json

from stage18b import measure, study
from stage18b.learner import Verified
from stage18b.run import lifetime
from stage18c.learner import Contextual

KEY, SEED = ["q7", "q8", "q9", "q10"], 99006


def main():
    worlds, labels, _, _ = study.four("sealed", KEY, SEED)
    saved = next(r for r in study.load(study.HERE / "results")["rows"]
                 if r["arm"] == "new" and r["seed"] == SEED and r["key"] == KEY)
    for name, make in (("XVIII-b", Verified), ("XVIII-c", Contextual)):
        row = lifetime(worlds, labels, SEED, "new", make=make)
        trace = measure.knowledge(row, worlds, labels)
        false = [i for i, v in enumerate(trace["established"]) if v]
        print(f"{name}: tasks with a false established fact {len(false)} (first {false[:1]}),"
              f" most {max(trace['established'])}")
        print("   success by visit", [sum(v["success"]) for v in row["visits"]],
              "| A back", row["visits"][3]["probes_before"], "| A after B,C",
              row["visits"][2]["a_probes"], "| bytes", row["bytes"])
        print("   established alone", {f"v{n} w{w}": e["share"]
                                      for n, v in enumerate(row["visits"])
                                      for w, e in v.get("core_exams", {}).items()})
        print("   facts established / held at end", trace["facts_established"][-1], "/",
              trace["facts_held"][-1], "| tasks with a false assumption",
              sum(v > 0 for v in trace["supposed"]))
        same = all(json.loads(json.dumps(a["logs"])) == b["logs"]
                   for a, b in zip(row["visits"], saved["visits"]))
        print("   every learning action equals the saved formal run:", same)


if __name__ == "__main__":
    main()
