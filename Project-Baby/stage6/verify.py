"""Independent physics, frozen-policy, checkpoint and scientific-claim checks for Stage V."""
import argparse
import ast
from collections import Counter, defaultdict
import gzip
import hashlib
from itertools import combinations, product
import json
from pathlib import Path
import pickle
import subprocess
import time

import numpy as np

from stage4 import history_verify as ref
from stage4.combined.history_diagnosis import admissible_answers, machine_bit
from stage4.history_learner import HistoryLearner, bank, bank_bytes
from .world import HistoryWorld
from stage4.verify import close, digest, equal, feed_hash, read


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
PREVIOUS = PROJECT / "stage4"


def frozen_file(revision, path):
    repo = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=HERE, text=True).strip())
    spec = f"{revision}:{path.resolve().relative_to(repo).as_posix()}"
    return subprocess.check_output(["git", "show", spec], cwd=repo)


def diagnose_board(model, queries, predictions):
    """Classify errors conditional on the comparator grammar, independently of Baby's predictions."""
    tables, labels, _, answers, lookup, _ = bank()
    remaining = np.arange(len(labels))
    paid = {}
    spent = 0
    first_unique = None
    unanimous_queries = 0
    for q in queries:
        word, bit = tuple(q["word"]), q["bit"]
        if word in paid:
            raise ValueError("Duplicate paid observation")
        paid[word] = bit
        bits = answers[lookup[word], remaining]
        unanimous_queries += int(not bits.any() or bits.all())
        remaining = remaining[bits == bit]
        spent += len(word) + 1
        if len(remaining) == 1 and first_unique is None:
            first_unique = spent
    if not len(remaining):
        raise ValueError("Comparator's correctly specified class excludes public observations")
    equal(paid, model.obs, "raw paid observations against checkpoint")
    result = Counter(boards=1, spent=spent, unique=int(first_unique is not None),
                     wrong=0, wrong_ambiguous=0, wrong_determinate=0, unanimous_queries=unanimous_queries,
                     spent_after_unique=0 if first_unique is None else spent-first_unique)
    state = model.learned_state()
    if model.method == "residual":
        conflicts = sum(machine_bit(model.hypothesis, word) != bit for word,bit in paid.items())
    else:
        ids = np.asarray(state["surviving_ids"], dtype=np.int64)
        fallback = state["fallback_machines"]
        if ids.ndim != 1 or np.any(ids < 0) or np.any(ids >= len(tables)) or len(np.unique(ids)) != len(ids):
            raise ValueError("Invalid or duplicated rule identifiers")
        if not (len(ids) or fallback):
            raise ValueError("Empty hypothesis committee")
        conflicts = 0
        # Apply each retained rule's transitions, bypassing both response memo and menu answer table.
        for word,bit in paid.items():
            pos = np.zeros(len(ids), dtype=np.uint8)
            for button in word:
                pos = tables[ids, pos, button]
            conflicts += int(np.count_nonzero(labels[ids,pos] != bit))
            conflicts += sum(machine_bit(rule, word) != bit for rule in fallback)
        result["retained_explanations"] += len(ids) + len(fallback)
        if conflicts:
            raise ValueError("Corrected learner retained a rule contradicting its paid evidence")
        if set(ids) != set(remaining):
            raise ValueError("Silently discarded a compact rule consistent with all paid observations")
    result.update(contradictory_boards=int(conflicts > 0), evidence_rule_conflicts=conflicts)
    for row in predictions:
        if row["predicted"] == row["actual"]:
            continue
        counts = admissible_answers(remaining, tuple(row["word"]))
        if not counts[row["actual"]]:
            raise ValueError("True held-out outcome excluded by the comparator grammar")
        result["wrong"] += 1
        result["wrong_ambiguous" if all(counts) else "wrong_determinate"] += 1
    return result


def historical():
    folder = PREVIOUS / "results" / "history-official"
    decision_file = PREVIOUS / "results" / "decision.json"
    equal(decision_file.read_bytes(), frozen_file("9572083",decision_file), "prior official decision seal")
    files = read(decision_file)["artifacts"]["history"]["files"]
    totals = defaultdict(Counter)
    for name in ["manifest.json", "audit.json"]:
        equal(digest(folder/name), files[name], "Stage IV " + name)
    for seed in read(folder/"manifest.json")["seeds"]:
        for family in ("binary","ternary"):
            tag = f"{seed}-{family}-residual"
            raw = f"runs/{tag}.json"
            checkpoint = f"checkpoints/{tag}.gz"
            for name in (raw,checkpoint):
                equal(digest(folder/name), files[name], "Stage IV archive " + name)
            run = read(folder/raw)
            models = ref.restore_models(folder/checkpoint)
            for j,(model,board) in enumerate(zip(models,run["boards"],strict=True)):
                rows = (row for row in run["predictions"] if row["board"] == j)
                totals[family].update(diagnose_board(model, board["queries"], rows))
    counts = totals["ternary"]
    equal(tuple(counts[x] for x in ("wrong","wrong_determinate","wrong_ambiguous","contradictory_boards")),
          (151,42,109,11), "original four diagnostic counts")
    return {family:dict(group) for family,group in totals.items()}


def restore_candidate(path):
    from .learner import Learner
    class Reader(pickle.Unpickler):
        def find_class(self, module, name):
            allowed = {(Learner.__module__,Learner.__name__):Learner,
                       ("collections","Counter"):Counter, ("numpy","dtype"):np.dtype,
                       ("numpy._core.numeric","_frombuffer"):np._core.numeric._frombuffer}
            if (module,name) not in allowed:
                raise ValueError(f"Unexpected checkpoint object {module}.{name}")
            return allowed[module,name]
    with gzip.open(path,"rb") as stream:
        value = Reader(stream).load()
    if type(value) is not tuple or not all(type(m) is Learner for m in value):
        raise ValueError("Candidate checkpoint has incorrect type")
    return value


def check_interface():
    from . import learner
    modules = set()
    tree = ast.parse(Path(learner.__file__).read_text(encoding="utf8"))
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node,ast.ImportFrom):
            if node.level:
                raise ValueError("Unaudited relative controller dependency")
            modules.add(node.module)
        elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name):
            if node.func.id in {"open","eval","exec","__import__"}:
                raise ValueError("Non-observation controller input")
    allowed = {"stage4.history_learner","itertools","collections","math","numpy","functools","accounting"}
    if modules - allowed:
        raise ValueError(f"Unaudited controller dependencies {modules-allowed}")
    ref.check_controller_interface()
    return sorted(modules)


def verify_worker(out,p,seed,family,method,candidate):
    from .learner import Learner, shared_bytes
    tag = f"{seed}-{family}-{method}"
    run = read(out/"runs"/(tag+".json"))
    equal((run["seed"],run["family"],run["method"]),(seed,family,method),"worker identity")
    checkpoint = out/"checkpoints"/(tag+".gz")
    corrected = method == candidate
    if corrected:
        models = restore_candidate(checkpoint)
    else:
        models = ref.restore_models(checkpoint)
        equal([type(m) for m in models],[HistoryLearner]*p["boards"],"control checkpoint type")
    world = HistoryWorld(seed,family)
    equal(len(models),p["boards"],"board count")
    counts = Counter()
    diagnostic = Counter()
    opportunity = hashlib.sha256()
    for j,(model,board,trace) in enumerate(zip(models,world.boards,run["boards"],strict=True)):
        feed_hash(opportunity,[board.start,board.transitions,board.lights])
        blank = Learner(method) if corrected else HistoryLearner(method)
        spent = ref.verify_acquisition(blank,board,trace,ref.input_menu(p["query_length"]),p["train_cost"])
        equal(ref.stamp(blank),trace["frozen_hash"],"retrained state")
        equal(ref.stamp(model),trace["frozen_hash"],"restored state")
        equal(model.learned_state(),blank.learned_state(),"checkpoint equality")
        counts.update(trained_boards=1,training_queries=len(trace["queries"]),training_cost=spent)
        expected_stop = blank.last if spent < p["train_cost"] else {"mode":"budget_exhausted"}
        equal(trace["stop"],expected_stop,"reason for stopping")
        if corrected or method == "residual":
            diagnostic.update(diagnose_board(model, trace["queries"], (r for r in run["predictions"] if r["board"]==j)))

    rows = iter(run["predictions"])
    seen = [set() for _ in models]
    for i in range(p["prediction_rounds"]):
        for j,word in enumerate(world.prediction_words(i)):
            row = next(rows)
            equal((i,j,word),(row["i"],row["board"],tuple(row["word"])),"held-out sequence")
            if len(word)<=p["query_length"] or word in seen[j] or word in models[j].obs:
                raise ValueError("Repeated or exposed prediction challenge")
            seen[j].add(word)
            actual = ref.final_bit(world.boards[j],word)
            forecast = models[j].predict(word)
            equal((actual,forecast),(row["actual"],row["predicted"]),"frozen forecast")
            counts.update(predictions=1,correct_predictions=int(actual==forecast),prediction_presses=len(word))
            feed_hash(opportunity,[i,j,word,actual])
    equal(next(rows,None),None,"unexpected prediction")
    refs = {}
    allowed = {}
    for size in (2,3):
        strict, nonempty = set(), set()
        for indices in combinations(range(len(models)),size):
            boards = tuple(world.boards[j] for j in indices)
            for targets in product((0,1), repeat=size):
                key = indices,targets,p["word_limit"]
                distance = refs[key] = ref.goal_reference(boards,targets,p["word_limit"])
                if distance[0]:
                    nonempty.add(key)
                    if distance[2]:
                        strict.add(key)
        allowed[size] = strict or nonempty, not bool(strict)
    plans = {}
    seen_goals = set()
    equal(len(run["goals"]),p["goals"],"goal count")
    for i,g in enumerate(run["goals"]):
        indices,targets,limit = key = world.challenge(i)
        equal((g["i"],g["indices"],g["targets"],g["limit"]),(i,list(indices),list(targets),limit),"objective identity")
        feasible,fallback = allowed[len(indices)]
        if key not in feasible:
            raise ValueError("Illegitimate objective")
        equal(fallback,g["used_fallback"],"irreducibility stratum")
        if key not in plans:
            plans[key] = ref.independent_plan(tuple(models[j] for j in indices),targets,limit)
        word = plans[key]
        answers = tuple(ref.final_bit(world.boards[j],word) for j in indices) if word is not None else None
        equal(list(word) if word is not None else None,g["word"],"chosen program")
        equal(list(answers) if answers is not None else None,g["actual"],"joint physics")
        best,dropped,strict,chance = refs[key]
        equal((best,strict),(g["optimal"],g["strict_joint"]),"true joint minimum")
        close(chance,g["random_success"],"uniform word chance")
        success = answers == targets
        shortest = success and len(word)==best
        equal((success,shortest),(g["success"],g["shortest"]),"goal labels")
        seen_goals.add((indices,targets))
        counts.update(goals=1,joint_success=int(success),shortest_programs=int(shortest),strict_joint=int(strict),
                      strict_solved=int(strict and success),random_success=chance,
                      submitted_presses=len(word) if word is not None else 0,
                      submitted_lamp_reads=len(targets) if word is not None else 0)
        feed_hash(opportunity,[i,indices,targets,limit,best,dropped,chance])

    ref.check_aliases(run["aliases"],world.boards,models,p["query_length"])
    for row in run["aliases"]:
        j = row["board"]
        u,v,suffix = map(tuple,(row["u"],row["v"],row["suffix"]))
        novel = all(w+suffix not in models[j].obs for w in (u,v))
        equal(row["wholly_novel"],novel,"prior alias exposure")
        counts.update(aliases=1,correct_aliases=int(row["correct"]),wholly_novel_aliases=int(novel),
                      correct_wholly_novel_aliases=int(novel and row["correct"]),
                      long_alias_pairs=int(row["out_of_menu"]),long_alias_correct=int(row["out_of_menu"] and row["correct"]))
        feed_hash(opportunity,[j,u,v,suffix])
    for model,trace in zip(models,run["boards"],strict=True):
        equal(ref.stamp(model),trace["frozen_hash"],"deployed knowledge changed")

    expected = dict(accuracy=counts["correct_predictions"]/counts["predictions"],joint=counts["joint_success"]/counts["goals"],
                    shortest=counts["shortest_programs"]/counts["goals"],cost=counts["training_cost"]/len(models),
                    unique_query_count=counts["training_queries"],alias=counts["correct_aliases"]/counts["aliases"] if counts["aliases"] else None,
                    strict_goals=counts["strict_joint"],distinct_goals=len(seen_goals),submitted_presses=counts["submitted_presses"],
                    submitted_lamp_reads=counts["submitted_lamp_reads"])
    for k,v in expected.items():
        if v is None:
            equal(run["metrics"][k],v,k)
        else:
            close(run["metrics"][k],v,k)
    resources = run["resources"]
    for k,cap in (("peak_learned_bytes","memory_bytes"),("process_peak_bytes","rss_bytes"),("wall_s","worker_s")):
        if not 0<resources[k]<=p[cap]:
            raise ValueError("Exceeded budget for " + k)
    equal(resources["checkpoint_bytes"],checkpoint.stat().st_size,"checkpoint size")
    bank_cost = shared_bytes() if corrected else bank_bytes() if method == "version" else 0
    equal(resources["bank_bytes"],bank_cost,"all shared search storage")
    if not (resources["bank_bytes"]<=resources["peak_learned_bytes"] and 0<resources["peak_ns"]<=p["call_ms"]*1e6
            and min(resources["train_ns"],resources["inference_ns"])>0 and resources["cpu_s"]>=0):
        raise ValueError("Invalid compute bill")
    return expected,counts,opportunity.hexdigest(),resources,diagnostic


def verify_summary(summary, per, totals, meters, p, seeds, candidate, methods, development):
    # The sealed independent Stage IV summary checker uses "residual" for its
    # candidate. Rename both rows bijectively before reusing its entire check.
    def role(method):
        return "previous" if method == "residual" else "residual" if method == candidate else method
    def map_rows(rows):
        return {tuple([*key[:-1],role(key[-1])]):v for key,v in rows.items()}
    projection = dict(summary)
    for key in ("groups","comparisons"):
        projection[key] = {f:{role(m):v for m,v in entries.items()} for f,entries in summary[key].items()}
    for family in p["families"]:
        equal(set(summary["groups"][family]),set(methods),"all comparison arms present")
        equal(set(summary["comparisons"][family]),set(p["controls"]+["residual","strongest"]),"prespecified contrasts")
        for values in summary["comparisons"][family].values():
            equal(set(values),{"accuracy","joint","cost_saving"},"all metrics reported")
    gates = ref.check_summary(projection,map_rows(per),map_rows(totals),map_rows(meters),
                              dict(p, methods=list(map(role,methods))),seeds)
    lows = [{metric:row["interval"][0] for metric,row in summary["comparisons"][fam]["strongest"].items()}
            for fam in p["families"]]
    routes = dict(performance_gain=all(min(x["accuracy"],x["joint"])>=.03 for x in lows),
                  interaction_saving=all(x["cost_saving"]>=.10 and min(x["accuracy"],x["joint"])>=-.02 for x in lows))
    if not development or "routes" in summary:
        equal(routes,summary["routes"],"same promotion route across both families")
    return gates


def check(out):
    start = time.monotonic()
    manifest = read(out/"manifest.json")
    p, seeds, candidate, methods = (manifest[k] for k in ("protocol","seeds","candidate","methods"))
    declared = read(HERE/"protocol.json")
    if manifest["development"]:
        # Engineering additions to documentation, test cases or candidate selection
        # after practice do not affect the original domain, budgets, or thresholds.
        for k in ("dev","families","boards","controls","train_cost","query_length","goals","advance","memory_bytes"):
            equal(p[k],declared[k],"development protocol " + k)
    else:
        equal(p,declared,"official protocol")
        equal(candidate,p["official_candidate"],"registered final candidate")
    equal(methods,[candidate,"residual","version","suffix"],"four registered arms")
    equal(seeds,p["dev"] if manifest["development"] else p["official"],"registered world sequence")
    equal(len(set(p["official"]+p["dev"]+p["prior_history_seeds"])),
          len(p["official"]+p["dev"]+p["prior_history_seeds"]),"disjoint seeds")
    old_rules = read(PREVIOUS/"history_protocol.json")
    for field in ("advance","families","controls","boards","train_cost","query_length","prediction_rounds","goals",
                  "word_limit","bootstrap","bootstrap_seed","worker_s","overall_minutes","memory_bytes","rss_bytes","call_ms"):
        equal(p[field],old_rules[field],"unchanged Stage IV " + field)
    source_hash = manifest["source_sha256"]
    required = {"stage6/learner.py","stage6/world.py","stage6/study.py","stage6/analysis.py","stage6/protocol.json",
                "stage4/history_learner.py","stage4/history_world.py","stage4/history_verify.py",
                "stage4/history_study.py","accounting.py"}
    if not required <= set(source_hash):
        raise ValueError("Missing code or protocol fingerprints")
    if not manifest["development"] and "stage6/verify.py" not in source_hash:
        raise ValueError("Auditor missing from official freeze")
    differences = []
    for name,expected in source_hash.items():
        path = PROJECT/name
        if not path.resolve().is_relative_to(PROJECT) or not path.is_file():
            raise ValueError("Invalid manifest path " + name)
        actual = digest(path)
        if actual != expected:
            differences.append(name)
        if not manifest["development"]:
            equal(actual,expected,"official file " + name)
            blob = frozen_file(manifest["commit"],path)
            equal(blob.replace(b"\r\n",b"\n"),path.read_bytes().replace(b"\r\n",b"\n"),"file at measured Git freeze")
    status = read(out/"status.json")
    equal(status["state"],"complete","study completion")
    if not 0<status["wall_s"]<=p["overall_minutes"]*60:
        raise ValueError("Overall wall budget exceeded")
    modules = check_interface()
    per, meters, totals, diag, paired, files = {}, {}, defaultdict(Counter), defaultdict(Counter), {}, {}
    workers = {f"{seed}-{f}-{m}" for seed in seeds for f in p["families"] for m in methods}
    for folder,extension in (("runs",".json"),("checkpoints",".gz")):
        equal({f.name for f in (out/folder).iterdir()},{w+extension for w in workers},"full archive inventory")
    for i,seed in enumerate(seeds,1):
        for family in p["families"]:
            opportunities = set()
            for method in methods:
                k = seed,family,method
                metrics,counts,opportunity,resources,diagnosis = verify_worker(out,p,*k,candidate)
                per[k],meters[k] = metrics,resources
                totals[family,method].update(counts)
                if diagnosis:
                    diag[family,method].update(diagnosis)
                opportunities.add(opportunity)
                for folder,ext in (("runs",".json"),("checkpoints",".gz")):
                    path = f"{folder}/{seed}-{family}-{method}{ext}"
                    files[path] = digest(out/path)
            equal(len(opportunities),1,"paired physical opportunities")
            paired[f"{seed}-{family}"] = opportunities.pop()
        print(f"Audited world {i}/{len(seeds)}",flush=True)
    summary = read(out/"summary.json")
    gates = verify_summary(summary,per,totals,meters,p,seeds,candidate,methods,manifest["development"])
    return dict(status="passed",development=manifest["development"],candidate=candidate,commit=manifest["commit"],
                manifest_sha256=digest(out/"manifest.json"),summary_sha256=digest(out/"summary.json"),
                programs_and_evaluations_sha256=files,independent_gates=gates,
                paired_opportunities=paired,counts={f"{f}/{m}":dict(c) for (f,m),c in totals.items()},
                diagnosis={f"{f}/{m}":dict(c) for (f,m),c in diag.items()},
                membership_replay=True,frozen_checkpoint_replay=True,independent_joint_minimum=True,
                unseen_alias_witness_coverage=True,all_retained_rules_checked=True,
                development_source_differences=differences,controller_imports=modules,wall_s=time.monotonic()-start)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path,nargs="?")
    parser.add_argument("--historical",action="store_true")
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    if args.historical == bool(args.out):
        parser.error("Supply a study directory or --historical")
    result = historical() if args.historical else check(args.out)
    output = args.output or (args.out/"audit.json" if args.out else None)
    if output:
        temp = output.with_suffix(output.suffix+".tmp")
        temp.write_bytes((json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
        temp.replace(output)
    print(json.dumps(result if args.historical else result["diagnosis"],indent=2))
