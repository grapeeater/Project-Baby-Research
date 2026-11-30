"""Why does the 12-task cycling schedule leave false facts in kept memory? Reruns a cycling
lifetime on audit physics and prints, task by task, what she believed, what happened to her
memories, and each memory's false facts against each world (prerequisites, locks, choices).

py -3.12 stage18/audit/a18_misfile.py trace p7 p8 p5 p6 98002
py -3.12 stage18/audit/a18_misfile.py sweep <n_seeds> <workers>     cycling on seeds 990001.., all four sets
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

from a18_common import HERE, Table, drive, mem_false, scene_for, worlds_for

SETS = [("p5", "p6", "p7", "p8"), ("p6", "p7", "p8", "p5"), ("p7", "p8", "p5", "p6"), ("p8", "p5", "p6", "p7")]


def cycle(names, seed, length=12, rounds=8, verbose=False, kind="short"):
    from stage18.learner import Persisting
    worlds, labels = worlds_for(names, seed)
    tables = [Table(r) for r in worlds[:3]]
    lr = Persisting("baby")
    lines, first_bad, t = [], None, 0
    born = []                      # per stored memory: (task it was adopted at, world then)
    summary = dict(task=[list(names), seed, length], adopted_across_switch=0, kept_mixed_tasks=0, p6_would_see=0)
    search_started = None
    for visit in range(rounds * 3):
        w = visit % 3
        for i in range(length):
            sc = scene_for(worlds[w], labels[w], seed, f"{kind}{visit}", i)
            ev = len(lr.events)
            was_searching = bool(lr.searching)
            level = lr.level(sc)
            row = drive(lr, worlds[w], sc, False, 80)
            lr.finish(level, row["solved"], len(sc.targets))
            new_events = lr.events[ev:]
            if "search" in new_events and not was_searching:
                # tasks already in the search when it opened (earlier doubtful tasks are put into it)
                search_started = (t - (len(lr.searching["tasks"]) - 1 if lr.searching else 0), w)
            if lr.searching and search_started is None:
                search_started = (t, w)
            while len(born) < len(lr.worlds):
                born.append((t, w, search_started))
                if "new" in new_events and search_started is not None:
                    first_task = search_started[0]
                    first_world = (first_task // length) % 3
                    summary["adopted_across_switch"] += first_world != w
            if not lr.searching:
                search_started = None
            # kept memory: every stored memory, with the confirmed state for the one she is in
            kept = []
            for k, m in enumerate(lr.worlds):
                if not lr.searching and k == lr.home:
                    m = lr.confirmed
                    if m is None:
                        continue
                f = [mem_false(tb, m) for tb in tables]
                kept.append((k, f))
            mixed = [(k, f) for k, f in kept if min(sum(x) for x in f) > 0]
            summary["kept_mixed_tasks"] += bool(mixed)
            summary["p6_would_see"] += bool(mixed)
            if mixed and first_bad is None:
                first_bad = t
            if verbose:
                state = "searching" if lr.searching else f"home {lr.home}"
                lines.append(f"t {t:3d} world {'ABC'[w]} task {i:2d} {'ok ' if row['success'] else 'bad'} acted {lr.acting} {state:10s}"
                             f" memories {len(lr.worlds)} events {new_events} | "
                             + " ".join(f"m{k}:" + "/".join(str(sum(x)) for x in f) for k, f in kept))
            t += 1
    final = [[list(mem_false(tb, m)) for tb in tables] for m in lr.worlds]
    summary.update(first_bad=first_bad, born=born, memories=len(lr.worlds), final=final,
                   ends_mixed=sum(min(sum(x) for x in f) > 0 for f in final),
                   ends_false_against_birth_world=sum(sum(f[b[1]]) > 0 for f, b in zip(final, born)),
                   events={e: lr.events.count(e) for e in set(lr.events)})
    return summary, lines


def run(task):
    return cycle(*task)[0]


if __name__ == "__main__":
    if sys.argv[1] == "trace":
        names, seed = tuple(sys.argv[2:6]), int(sys.argv[6])
        s, lines = cycle(names, seed, verbose=True)
        text = "\n".join(lines) + "\n" + json.dumps(s) + "\n"
        open(HERE / f"out_misfile_trace_{'_'.join(names[:3])}_{seed}.txt", "w").write(text)
        lo = max(0, (s["first_bad"] or 0) - 30)
        print("\n".join(lines[lo:lo + 60]))
        print(json.dumps(s))
    else:
        n, workers = int(sys.argv[2]), int(sys.argv[3])
        lengths = (6, 12, 20, 30)
        work = [(names, seed, length, 96 // length if length <= 12 else 4) for names in SETS
                for seed in range(990001, 990001 + n) for length in lengths]
        with ProcessPoolExecutor(max_workers=workers) as pool:
            outs = list(pool.map(run, work, chunksize=1))
        json.dump(outs, open(HERE / "out_misfile_sweep.json", "w"))
        for length in lengths:
            mine = [o for o in outs if o["task"][2] == length]
            print(f"visits of {length} tasks: lifetimes {len(mine)} | end with a mixed memory {sum(o['ends_mixed'] > 0 for o in mine)}"
                  f" | end with a memory false against the world it was adopted in {sum(o['ends_false_against_birth_world'] > 0 for o in mine)}"
                  f" | memories at end {sorted(o['memories'] for o in mine)}"
                  f" | new memories adopted from a search that began in another world {sum(o['adopted_across_switch'] for o in mine)}")
