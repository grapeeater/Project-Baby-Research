"""Independent recomputation from recorded Stage IX row data."""
import hashlib
import json
import math
import subprocess
from pathlib import Path

import numpy as np
from stage4.history_world import _board
from stage8.study import families

ROOT = Path(__file__).resolve().parent.parent
TYPES = ("binary", "ternary", "mixed", "shift")
ARMS = ("baby", "blank", "stage5", "control")
LIVES = tuple(range(9101, 9111))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    results = ROOT / "results"
    summary = json.loads((results / "summary.json").read_text())
    data, hashes = {}, {}
    for kind in TYPES:
        for life in LIVES:
            reference = None
            expected_families = families(kind, life)
            for arm in ARMS:
                path = results / f"{kind}-{life}-{arm}.jsonl"
                with path.open() as stream:
                    rows = [json.loads(line) for line in stream]
                if len(rows) != 600:
                    raise ValueError("Missing or excess boards")
                identities = []
                for k, row in enumerate(rows):
                    if row["k"] != k or row["seed"] != life * 1000 + k or row["family"] != expected_families[k]:
                        raise ValueError("Seed or board order differs")
                    if not 0 <= row["cost"] <= 80 or row["failed"] != (row["wrong_words"] > 0):
                        raise ValueError("Invalid cost or failure status")
                    identities.append((row["seed"], row["family"], row["board"]))
                    if arm == "baby":
                        board, _ = _board(row["seed"], row["family"], 0)
                        if row["board"] != json.loads(json.dumps([board.start, board.transitions, board.lights])):
                            raise ValueError("Recorded board physics differs")
                if reference is None:
                    reference = identities
                elif identities != reference:
                    raise ValueError("Different boards across arms")
                data[kind,life,arm] = rows
                hashes[path.name] = sha(path)
    def costs(kind, arm, start=0, stop=600):
        return np.array([sum(x["cost"] for x in data[kind,life,arm][start:stop]) for life in LIVES])
    picks = np.random.default_rng(80000).integers(0,10,(10000,10))
    def ratio(a,b):
        draws=a[picks].sum(axis=1)/b[picks].sum(axis=1)
        low,high=np.percentile(draws,[2.5,97.5])
        return float(a.sum()/b.sum()),float(low),float(high)
    def verify_triplet(actual, expected, label):
        for x,key in zip(actual,("estimate","low","high")):
            if not math.isclose(x,expected[key],rel_tol=1e-10,abs_tol=1e-10):
                raise ValueError(f"Recomputed {label} {key} differs")
    failures = sum(row["failed"] for k in TYPES for L in LIVES for row in data[k,L,"baby"])
    if failures != 13 or failures != summary["gates"]["G1"]["failed"]:
        raise ValueError("Overall failure count differs")
    g2={}
    for k in TYPES:
        g2[k]=ratio(costs(k,"baby"),costs(k,"control"))
        verify_triplet(g2[k],summary["gates"]["G2"]["types"][k],"G2 "+k)
    for arm in ("control","blank"):
        estimate,low,high=ratio(costs("binary","baby",300),costs("binary",arm,300))
        expected=summary["gates"]["G3"]["against_"+arm]
        verify_triplet((1-estimate,1-high,1-low),expected,"G3 "+arm)
    before=costs("shift","baby",150,200)/50
    after=costs("shift","baby",450,600)/150
    recovery=ratio(after,before)
    verify_triplet(recovery,summary["gates"]["G5"]["recovery_ratio"],"G5 recovery")
    shifted=sum(row["failed"] for L in LIVES for row in data["shift",L,"baby"][200:400])
    ternary_late=sum(row["failed"] for L in LIVES for row in data["ternary",L,"baby"][300:600])
    if shifted != 3 or ternary_late != 0:
        raise ValueError("G4/G5 counts differ")
    z=1.959963984540054
    def upper(f,n):
        p=f/n
        return (p+z*z/(2*n)+z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
    gates=dict(G1=failures/24000<=.005 and upper(failures,24000)<=.01,
               G2=all(v[2]<=1.02 for v in g2.values()),
               G3=all(summary["gates"]["G3"]["against_"+a]["low"]>=.10 for a in ("control","blank")),
               G4=ternary_late==0 and g2["ternary"][2]<=1.02,
               G5=shifted/2000<=.005 and upper(shifted,2000)<=.01 and recovery[0]<=1.05,
               G6=summary["gates"]["G6"]["seeds_disjoint"] and summary["gates"]["G6"]["identical_boards"])
    if any(gates[k] != summary["gates"][k]["passed"] for k in gates):
        raise ValueError("Gate result differs")
    for commit,path in (("3291d94","Project-Baby/stage9/selection.json"),
                        ("d8a81cb","Project-Baby/stage9/PROTOCOL.md")):
        current=ROOT.parent.parent / path
        blob=subprocess.check_output(["git","show",commit+":"+path],cwd=ROOT)
        if blob.replace(b"\r\n",b"\n")!=current.read_bytes().replace(b"\r\n",b"\n"):
            raise ValueError("Pre-run selection or protocol differs")
    result=dict(status="passed",scope="Independent recomputation of recorded costs, failure counts, intervals and paired board identities; the reported wrong-word counts are not independently reproduced by this aggregate audit.",
                boards=len(data)*600, distinct_rows_files=len(data), gates=gates,
                failures=failures,shifted_failures=shifted,ternary_late_failures=ternary_late,
                recovery=recovery,summary_sha256=sha(results/"summary.json"),raw_sha256=hashes,
                limitations=["A run-once claim and private execution history cannot be independently established from these records.",
                             "Rows do not record paid query transcripts or per-word predictions. Full action-level replay is unavailable from the raw rows.",
                             "The 24,000 baby rows include 12,000 distinct boards because family types share seeds.",
                             "The declared recovery gate uses the owner's one-sided amendment and differs from Stage VIII."])
    output=ROOT/"audit"/"results_check.json"
    output.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(json.dumps({"status":result["status"],"gates":gates,"rows":result["boards"]},indent=2))


if __name__ == "__main__":
    main()
