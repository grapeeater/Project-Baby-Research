"""H6/H7 under the protocol's words: 'explanations agree on every pair' read as unanimity.
Also: how much of each probe rested on proven facts, and false beliefs per family."""
import sys, pickle, gzip, json
from pathlib import Path
import numpy as np
P = Path(r"C:\Users\jdman\Documents\DaveLM-Research-Lab\Project-Baby"); sys.path.insert(0, str(P))
from stage11.env import Scene
from stage12.learner import TUPLES, library, pair_id
from stage13.learner import vote_each
from stage13.study import family
R = P / "stage13" / "results"
LIB = np.unpackbits(library()[0], axis=1).astype(bool)
FRESH = [f"f{i}" for i in range(1, 9)]; FAM = ["alpha", "beta", "toddler"]; ALL = FRESH + FAM + ["s2"]
S = json.load(open(R / "summary.json"))["reachability"]
good = [n for n in FRESH if all(S[f"{n}/{l}"]["current"] for l in range(80001, 80013))]; unreach = [n for n in FRESH if n not in good]
rows = []


def unanimous(rel, tier, pair):
    """True if every live explanation gives the same verdict on this unproven pair."""
    if tier == 0: return False
    if tier == 2:
        lit, tab, _ = rel.broader(); h = vote_each(lit, tab, [pair])[:, 0]
        return bool(h.all() or not h.any())
    verdicts = []
    parts = rel.hypotheses()
    if len(parts):
        h = np.where(parts >= 0, LIB[np.clip(parts, 0, None), pair], True).all(1)
        if not (h.all() or not h.any()): return False
        verdicts.append(bool(h[0]))
    for cells, g, b in rel.lookups():
        c = cells[pair]
        if not g[c] and not b[c]: return False            # that lookup has no verdict here
        verdicts.append(bool(g[c]))
    return len(set(verdicts)) == 1


for n in ALL:
    for l in range(80001, 80013):
        rules = family(n, l)
        d = json.load(gzip.open(R / f"{n}-stable-{l}-baby.json.gz", "rt"))
        lr = pickle.loads((R / "checkpoints" / f"{n}-stable-{l}-baby.pkl").read_bytes()); lr.frozen = True
        rel = lr.relations; tier = rel.tier(); ctx = lr.contexts[lr.current]
        allp = [(t, u) for t in TUPLES for u in TUPLES if t != u]
        bel = np.array([rel.probability(t, u) > 0.5 for t, u in allp]); tr = np.array([rules.requires(t, u) for t, u in allp])
        for p in d["probes"]:
            T = tuple(tuple(t) for t in p["targets"]); sc = Scene(T, tuple(p["goals"]))
            assert lr.confident(sc) == p["confident"]
            und = [pair_id(t, u) for t in T for u in T if t != u and pair_id(t, u) not in rel.yes and pair_id(t, u) not in rel.no]
            strict_pairs = all(unanimous(rel, tier, q) for q in und)
            # choices "clearly known": coded as best score >= 0.9; strict reading = shown by an action (single choice left)
            need, stack = set(sc.goals), list(sc.goals)
            while stack:
                i = stack.pop()
                for j in range(len(T)):
                    if j not in need and j != i and rel.probability(T[i], T[j]) > 0.5: need.add(j); stack.append(j)
            shown = all((lambda m: m != 15 and not m & (m - 1))(ctx.own.get((s, T[i]), 15)) for i in need for s in (0, 1))
            soft = all(max(ctx.scores(s, T[i])) >= 0.9 for i in need for s in (0, 1))
            true_edges = [pair_id(T[i], T[j]) for i in range(len(T)) for j in range(len(T)) if i != j and rules.requires(T[i], T[j])]
            rows.append(dict(n=n, l=l, ok=p["success"], coded=p["confident"], strict=strict_pairs and soft, strictest=strict_pairs and shown,
                             edges=len(true_edges), edges_proven=sum(e in rel.yes for e in true_edges), undecided=len(und), pairs=len(T) * (len(T) - 1),
                             choices_shown=shown, tier=tier))
        print(n, l, "tier", tier, "false beliefs", int((bel & ~tr).sum()), "missed", int((~bel & tr).sum()), "of", int(tr.sum()), flush=True)
pickle.dump(rows, open(Path(__file__).with_name("a13_conf.pkl"), "wb"))


def rep(g, key):
    ev = [r for r in rows if r["n"] in g]; sure = [r for r in ev if r[key]]
    return dict(confident=round(len(sure) / len(ev), 4), right_when=round(float(np.mean([r["ok"] for r in sure])), 4) if sure else None, n_sure=len(sure))


for key in ("coded", "strict", "strictest"):
    print(key, "H6", rep(good + FAM, key), "H7", rep(unreach, key))
    print("   ", {n: rep([n], key) for n in ALL})
print("share of true prerequisite links in probes already proven as facts", {n: round(sum(r["edges_proven"] for r in rows if r["n"] == n) / max(1, sum(r["edges"] for r in rows if r["n"] == n)), 4) for n in ALL})
print("share of probe pairs not settled by facts", {n: round(sum(r["undecided"] for r in rows if r["n"] == n) / sum(r["pairs"] for r in rows if r["n"] == n), 4) for n in ALL})
print("probes whose needed choices were all shown by action", {n: round(float(np.mean([r["choices_shown"] for r in rows if r["n"] == n])), 4) for n in ALL})
