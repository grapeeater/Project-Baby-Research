"""P3 looked at more closely, from the D curves saved by a18_replay.py. Description only: nothing
here re-judges the run.

py -3.12 stage18/audit/a18_p3.py     writes out_p3.txt
"""
import json

import numpy as np

from a18_common import HERE

C = np.load(HERE / "out_curves.npy")
keys = json.load(open(HERE / "out_curve_keys.json"))
her, new, truth = C[0], C[1], C[2]
out = []
out.append(f"persistent and strict D curves identical: her {np.array_equal(C[0], C[3])} new {np.array_equal(C[1], C[4])} truth {np.array_equal(C[2], C[5])}")
out.append(f"largest difference her persistent - strict: {np.abs(C[0] - C[3]).max():.3f}; mean {np.mean(C[0] - C[3]):+.4f}")


def count(t):
    c = t.mean(0)
    return next((k for k, v in enumerate(c) if v >= 0.9 - 1e-9), t.shape[1])


out.append("pooled curves at k = 15..30 (her / truth / new):")
for k in range(15, 31):
    out.append(f"  k {k}: {her[:, k].mean():.4f} {truth[:, k].mean():.4f} {new[:, k].mean():.4f}")
sets = sorted({tuple(k[0]) for k in keys})
for s in sets:
    ix = [i for i, k in enumerate(keys) if tuple(k[0]) == s]
    out.append(f"set D={s[3]}: tasks to 90% her {count(her[ix])} truth {count(truth[ix])} new {count(new[ix])} (31 = never) | mean over k "
               f"her {her[ix].mean():.3f} truth {truth[ix].mean():.3f} new {new[ix].mean():.3f} | at k=30 her {her[ix][:, 30].mean():.3f} truth {truth[ix][:, 30].mean():.3f} new {new[ix][:, 30].mean():.3f}"
               f" | lifetimes where truth's mean is below new's: {int((truth[ix].mean(1) < new[ix].mean(1)).sum())} of {len(ix)}")
# how jumpy is the registered statistic: leave one lifetime out
loo = [(count(np.delete(her, i, 0)), count(np.delete(truth, i, 0)), count(np.delete(new, i, 0))) for i in range(len(keys))]
out.append(f"leave one lifetime out, tasks to 90%: her {sorted(set(x[0] for x in loo))} truth {sorted(set(x[1] for x in loo))} new {sorted(set(x[2] for x in loo))}")
rng = np.random.default_rng(7)
bs = np.array([[count(t[pk]) for t in (her, truth, new)] for pk in (rng.integers(0, 48, 48) for _ in range(10000))])
out.append(f"bootstrap of tasks to 90%: her 2.5-97.5% {np.percentile(bs[:, 0], [2.5, 97.5])} truth {np.percentile(bs[:, 1], [2.5, 97.5])} new {np.percentile(bs[:, 2], [2.5, 97.5])};"
           f" new never reaches 90% in {np.mean(bs[:, 2] == 31):.3f} of resamples")
# candidate statistics for a future registration, described on this run
area = lambda t: t[:, 1:].mean(1)         # share of D questions solved, averaged over tasks 1-30
for name, f in (("mean share solved over D tasks 1-30", area), ("share solved after 10 D tasks", lambda t: t[:, 10]),
                ("share solved after 20 D tasks", lambda t: t[:, 20])):
    g, gt = f(her) - f(new), f(truth) - f(new)
    rng = np.random.default_rng(11)
    b = np.array([(g[pk].mean(), gt[pk].mean()) for pk in (rng.integers(0, 48, 48) for _ in range(10000))])
    # resampling whole sets of 12 (4 clusters) is too few to bootstrap; give the per-set gains instead
    per = [float(g[[i for i, k in enumerate(keys) if tuple(k[0]) == s]].mean()) for s in sets]
    pert = [float(gt[[i for i, k in enumerate(keys) if tuple(k[0]) == s]].mean()) for s in sets]
    out.append(f"{name}: her gain over new {g.mean():+.4f} [{np.percentile(b[:, 0], 2.5):+.4f}, {np.percentile(b[:, 0], 97.5):+.4f}],"
               f" truth's {gt.mean():+.4f} [{np.percentile(b[:, 1], 2.5):+.4f}, {np.percentile(b[:, 1], 97.5):+.4f}],"
               f" ratio {g.mean() / gt.mean():.2f} [{np.percentile(b[:, 0] / b[:, 1], 2.5):.2f}, {np.percentile(b[:, 0] / b[:, 1], 97.5):.2f}];"
               f" ahead of new in {int((g > 0).sum())}, behind in {int((g < 0).sum())}; per set her {[round(x, 3) for x in per]} truth {[round(x, 3) for x in pert]}")
text = "\n".join(out)
print(text)
open(HERE / "out_p3.txt", "w").write(text + "\n")


# ---- appended: how often each rule passes, on this run's and on development curves ---------
def registered(h, t, n, rng):
    ch, ct, cn = count(h), count(t), count(n)
    if not (cn < 31 and ct < 31 and cn > ct and ch < 31 and 5 * (cn - ch) >= 4 * (cn - ct)):
        return False
    low = np.percentile([1 - count(h[pk]) / max(1, count(n[pk])) for pk in (rng.integers(0, len(h), len(h)) for _ in range(1000))], 2.5)
    return low > 0


def paired(h, t, n, rng):
    g, gt = h[:, 1:].mean(1) - n[:, 1:].mean(1), t[:, 1:].mean(1) - n[:, 1:].mean(1)
    b = np.array([(g[pk].mean(), gt[pk].mean()) for pk in (rng.integers(0, len(g), len(g)) for _ in range(1000))])
    return bool(np.percentile(b[:, 1], 2.5) > 0 and np.percentile(b[:, 0], 2.5) > 0 and g.mean() >= 0.8 * gt.mean())


more = []
flips = sum(not (5 * (c - a) >= 4 * (c - b)) for a, b, c in loo)
more.append(f"leave one lifetime out: the '80% of truth' condition fails in {flips} of {len(loo)}")
import json as _json
from a18_common import ROOT
samples = {"this run (48 lifetimes, 4 D worlds)": (her, truth, new)}
for f in ("transfer-wide-1", "transfer-wide-2"):
    dd = _json.load(open(ROOT / "stage18" / "dev" / f"{f}.json"))
    ks = sorted(dd)
    arr = {a: np.array([dd[k][a] for k in ks])[:, :, 0] for a in ("mine", "truth", "new")}
    samples[f"development {f} ({len(ks)} lifetimes, {len({k.rsplit('-', 1)[0] for k in ks})} world sets)"] = (arr["mine"], arr["truth"], arr["new"])
for name, (h, t, n) in samples.items():
    rng = np.random.default_rng(5)
    res = {}
    for size in (24, 48):
        a = b = 0
        for _ in range(200):
            pk = rng.integers(0, len(h), size)
            a += registered(h[pk], t[pk], n[pk], rng)
            b += paired(h[pk], t[pk], n[pk], rng)
        res[size] = (a / 200, b / 200)
    more.append(f"{name}: tasks to 90% her {count(h)} truth {count(t)} new {count(n)}; mean share over tasks 1-30 her {h[:, 1:].mean():.3f} truth {t[:, 1:].mean():.3f} new {n[:, 1:].mean():.3f};"
                f" share of resampled runs that pass, registered rule / paired rule: 24 lifetimes {res[24][0]:.2f} / {res[24][1]:.2f}, 48 lifetimes {res[48][0]:.2f} / {res[48][1]:.2f}")
text2 = "\n".join(more)
print(text2)
open(HERE / "out_p3.txt", "a").write(text2 + "\n")
