"""Post hoc replay of practice board 31219/0; used solely to explain its failures."""
import argparse
import json
from pathlib import Path

from stage4.combined.history_diagnosis import admissible_answers
from stage4.history_verify import final_bit, input_menu, stamp
from stage4.verify import digest, equal, read
from stage5.verify import restore_candidate
from stage5.world import HistoryWorld


def follow_split(directory, board, words, law_bits, policy, budget, depth):
    folder = directory / ("dev-" + policy)
    audit = read(folder/"audit.json")
    if audit["status"] != "passed" or not audit["development"]:
        raise ValueError("Practice diagnostic requires a verified development archive")
    stem = f"31219-ternary-{policy}"
    run_name, checkpoint_name = f"runs/{stem}.json", f"checkpoints/{stem}.gz"
    for name in (run_name, checkpoint_name):
        equal(digest(folder/name), audit["programs_and_evaluations_sha256"][name], "sealed practice evidence")
    original = read(folder/run_name)
    model = restore_candidate(folder/checkpoint_name)[0]
    baseline = original["boards"][0]
    equal(stamp(model), baseline["frozen_hash"], "unmodified practice checkpoint")
    paid = baseline["cost"]
    rows = []
    def snapshot():
        learned = model.learned_state()
        answers = [model.predict(word) for word in words]
        if learned["fallback_machines"]:
            raise ValueError("This practice witness did not use prefix fallback")
        return dict(spent=paid, survivors=learned["surviving_ids"], predictions=answers,
                    errors=sum(a!=b for a,b in zip(answers,law_bits,strict=True)))

    before = snapshot()
    published = [r for r in original["predictions"] if r["board"]==0]
    equal(words,[tuple(r["word"]) for r in published],"development test words")
    equal(before["predictions"],[r["predicted"] for r in published],"published frozen predictions")
    equal(law_bits,[r["actual"] for r in published],"published practice readouts")
    # The choice uses only live model IDs, the eligible public menu and remaining budget.
    # Held-out words/bits are never inputs to choosing experiments.
    state = before
    while len(state["survivors"])>1:
        chosen = None
        for word in input_menu(depth):
            if word in model.obs or len(word)+1 > budget-paid:
                continue
            counts = admissible_answers(state["survivors"],word)
            if all(counts):
                chosen = word,counts
                break
        if chosen is None:
            break
        word,counts = chosen
        bit = final_bit(board,word)
        model.observe(word,bit)
        paid += len(word)+1
        state = snapshot()
        rows.append(dict(query=word, support_before=counts, readout=bit, extra_cost=len(word)+1, after=state))
    return dict(policy=policy, original_checkpoint_sha256=digest(folder/checkpoint_name),
                original_stop=baseline["stop"], before=before, additional_queries=rows,
                final_errors=state["errors"], final_cost=paid, identified=len(state["survivors"])==1)


def diagnose(directory):
    p = read(directory/"dev-consistent"/"manifest.json")["protocol"]
    world = HistoryWorld(31219,"ternary")
    board = world.boards[0]
    words = [world.prediction_words(i)[0] for i in range(p["prediction_rounds"])]
    bits = [final_bit(board,word) for word in words]
    return dict(scope="Selected after failures on development world 31219, ternary board 0. No formal board or policy changed.",
                comparator_class="Canonical minimal machines of one through three states",
                choice="First shortest affordable query on which surviving rules disagree, breaking ties lexicographically. Continue until identification or exhaustion.",
                seed=31219,family="ternary",board=0,physical_budget=p["train_cost"],
                assessed_words=words,actual_outputs=bits,
                trials=[follow_split(directory,board,words,bits,method,p["train_cost"],p["query_length"])
                        for method in ("consistent","adaptive")])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results",type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    receipt=diagnose(args.results)
    args.output.write_bytes((json.dumps(receipt,indent=2,allow_nan=False)+"\n").encode())
    for trial in receipt["trials"]:
        print(trial["policy"], [(q["query"],q["readout"],q["support_before"],q["after"]["spent"],q["after"]["errors"])
                                for q in trial["additional_queries"]], flush=True)
