"""Read-only desktop window for following the Stage III learning experiment."""

import argparse
import gzip
import hashlib
import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from viewer import ROOT, Viewer, put, readout, tree


RESULTS = ROOT / "stage3" / "results"
RUNS = {"Formal experiment": "official", "Development rehearsal": "development"}
STRATEGIES = {
    "route_only": "Choose a route without buying a test",
    "single_1": "Consider one test for this job",
    "single_2": "Consider one test over two jobs",
    "single_5": "Consider one test over five jobs",
    "cross_surprise": "Consider testing a second reader after a surprising first result",
    "cross_close": "Consider a second test if the competing routes remain close",
    "stage2_two_job": "Use the original two-job planner",
}
METHODS = {"baby": "Baby", "linucb": "Learning baseline (LinUCB)",
           "stage2_baby": "Stage II Baby", "stage2_adaptive": "Stage II adaptive planner",
           "no_context": "Baby without task context", "one_step": "One-job lookahead",
           "untrained": "Untrained strategy selector", "transfer_reset": "Strategy learning reset"}
CONDITIONS = {"source":"Training", "stable":"Stable rules", "delayed":"Delayed payoff",
              "coupled":"Interacting readers", "switching":"Changing rules",
              "retention_before":"Familiar jobs before transfer",
              "retention_parcel":"Familiar jobs after parcel transfer",
              "retention_stream":"Familiar jobs after stream transfer"}


def units(x):
    if not isinstance(x, (int, float)):
        return "—"
    return f"{x:.2g}" if 0 < abs(x) < .0001 else f"{x:,.4f}".rstrip("0").rstrip(".")


def label(x):
    return str(x).replace("_", " ").replace("-", " ")


def strategy(key):
    return STRATEGIES.get(key, label(key)) if key else "Strategy not recorded"


def where(row):
    dom = {"parcel": "Parcel dispatch", "stream": "Streaming parser"}.get(row.get("domain"), row.get("domain"))
    job = row.get("job")
    return " · ".join(str(x) for x in [dom, CONDITIONS.get(row.get("condition"),row.get("condition")),
             f"job {job}" if job is not None else None, METHODS.get(row.get("method"), row.get("method")),
             f"world {row['seed']}" if "seed" in row else None] if x is not None)


def evidence_story(row):
    why = row.get("first_reason") or row.get("reason") or {}
    learning = row.get("learning") or {}
    strat = row.get("strategy") or why.get("strategy")
    horizon = row.get("horizon") or why.get("horizon")
    sections = [("Environment and job", where(row)), ("Investigation strategy", strategy(strat))]
    if horizon:
        sections.append(("How far it looked ahead", f"{horizon} job{'s' if horizon != 1 else ''} in its planning calculation."))
    probes = row.get("probes", [])
    outcomes = row.get("outcomes", [])
    if isinstance(probes, list):
        observations = []
        for i, p in enumerate(probes):
            result = outcomes[i] if isinstance(outcomes, list) and i < len(outcomes) else None
            report = ("passed" if result else "failed") if isinstance(result, bool) else str(result)
            observations.append(f"Reader {p}" + (f" {report}" if result is not None else ""))
        sections.append(("What it did", ". ".join(observations) + "." if probes else "It went straight to production without paying for a test."))
    reasons = []
    criteria = {"positive expected benefit after fee": "Buy a test only when its estimated benefit exceeds its price.",
                "route without paid information": "This strategy uses only feedback from the route it takes.",
                "buy when expected two-job benefit exceeds sample fee": "Buy the test if its estimated two-job benefit exceeds its price."}
    if why.get("criterion"):
        reasons.append(criteria.get(why["criterion"], str(why["criterion"])))
    if why.get("expected_benefit") is not None:
        phrase = f"Estimated benefit of the first test: {units(why['expected_benefit'])}."
        if why.get("probe_fee") is not None:
            phrase += f" Posted fee: {units(why['probe_fee'])}."
        reasons.append(phrase)
    if isinstance(why.get("evidence"), dict) and strat in why["evidence"]:
        reasons.append(f"{why['evidence'][strat]} previous completed training blocks used this strategy.")
    estimate = (why.get("estimates") or {}).get(strat, {})
    if estimate.get("predicted_return") is not None:
        reasons.append(f"Predicted normalized return for this strategy: {units(estimate['predicted_return'])}.")
    if reasons:
        sections.append(("Evidence available when choosing", "\n".join(reasons)))
    second = row.get("second_reason") or {}
    if second:
        explanation = {"first outcome did not pass the second-test guard":
                       "The first result did not meet this strategy’s condition for buying another test."}
        why_second = second.get("criterion", "")
        text = explanation.get(why_second, criteria.get(why_second, why_second))
        if second.get("guard"):
            text += f" It checked the {label(second['guard'])} condition."
        if second.get("first_outcome_probability") is not None:
            text += f" The first result had predicted probability {second['first_outcome_probability']:.1%}."
        if second.get("net_benefit") is not None:
            text += f" Estimated benefit after the second fee: {units(second['net_benefit'])}."
        if text:
            sections.append(("Why it considered a second test", text))
    if "success" in row and row["success"] is not None:
        result = "Correct" if row["success"] else "Incorrect"
        parts = [f"{result} production result" + (f" using reader {row['route']}." if row.get("route") else ".")]
        reward = (row.get("public") or {}).get("reward")
        if reward is not None:
            parts.append(f"Gross reward: {units(reward if row['success'] else 0)}.")
        if row.get("route_fee") is not None:
            parts.append(f"Route fee: {units(row['route_fee'])}.")
        if isinstance(row.get("fee"), (int,float)):
            parts.append(f"Test fees paid: {units(row['fee'])}.")
        if isinstance(row.get("net"), (int,float)):
            parts.append(f"Net earnings after fees: {units(row['net'])}.")
        sections.append(("What this job earned", " ".join(parts)))
    revisions = []
    for i, observation in enumerate(row.get("changes") or []):
        if not isinstance(observation,dict) or any(observation.get(k) is None for k in ("badge","before","after","passed")):
            continue
        kind = f"Test {i+1}" if i < len(probes) else "Production"
        observed = "passed" if observation["passed"] else "failed"
        revisions.append(f"{kind} · reader {observation['badge']} {observed}. Estimated reliability changed from "
                         f"{observation['before']:.1%} to {observation['after']:.1%}.")
    if revisions:
        sections.append(("How the evidence changed its beliefs", "\n".join(revisions)))
    if learning.get("updated"):
        text = f"Completed a block of {learning.get('jobs', 'recorded')} jobs."
        if learning.get("block_return") is not None:
            text += f" Its realized average normalized return was {units(learning['block_return'])}."
        if all(learning.get(k) is not None for k in ("prediction_before","prediction_after")):
            text += f" The estimated return changed from {units(learning['prediction_before'])} to {units(learning['prediction_after'])}."
        sections.append(("What the learner updated", text))
    elif learning.get("updated") is False:
        sections.append(("Strategy evidence", "No strategy estimate changed on this job."))
    return sections


def effect_type(row):
    longest = row["horizons"].get("12", {})
    raw = longest.get("classification", row.get("classification", row.get("category", "")))
    for word, term in [("benefi","Helpful"),("help","Helpful"),("wast","Wasteful"),
                       ("harm","Harmful"),("tie","Tie"),("neutral","Tie")]:
        if word in str(raw).lower():
            return term
    diff = longest.get("difference")
    if diff is None:
        return "Unclassified"
    if abs(diff) < 1e-10:
        return "Tie"
    if diff > 0:
        return "Helpful"
    changes = longest.get("changed_choices", longest.get("changed_downstream"))
    if changes is None:
        return "Net loss"
    return "Harmful" if changes else "Wasteful"


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load(path):
    with path.open(encoding="utf-8-sig") as stream:
        return json.load(stream)


class FollowWindow:
    def __init__(self, root, results=RESULTS, interval=800):
        self.root, self.results, self.interval = root, Path(results), interval
        root.title("Project Baby · Stage III · Follow experiment")
        root.geometry("1050x735")
        root.minsize(760, 530)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.run = tk.StringVar(value="Formal experiment")
        self.status = tk.StringVar()
        self.progress = tk.StringVar()
        self.paused = False
        self.timer = None
        self.stamps = {}
        self.snapshot = {}
        self.verified = False
        self.samples = []
        self.history = []
        self.history_pos = -1
        self.recording = None
        self.follow_latest = True
        self.archives = []
        shell = ttk.Frame(root, padding=14)
        shell.pack(fill="both", expand=True)
        toolbar = ttk.Frame(shell)
        toolbar.pack(fill="x")
        picker = ttk.Combobox(toolbar, values=list(RUNS), state="readonly",
                              textvariable=self.run, width=23)
        picker.pack(side="left")
        picker.bind("<<ComboboxSelected>>", lambda _: self.reset_source())
        self.pause_button = ttk.Button(toolbar, text="Pause view", command=self.toggle_pause)
        self.pause_button.pack(side="left", padx=6)
        ttk.Button(toolbar, text="Open recording…", command=self.pick_recording).pack(side="left")
        ttk.Button(toolbar, text="Follow run", command=self.reset_source).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Stage II viewer", command=lambda: self.archive(2)).pack(side="right")
        ttk.Button(toolbar, text="Stage I viewer", command=lambda: self.archive(1)).pack(side="right", padx=5)
        ttk.Label(shell, textvariable=self.status, font=("Segoe UI", 16, "bold"),
                  wraplength=950).pack(anchor="w", pady=(13, 3))
        ttk.Label(shell, textvariable=self.progress, wraplength=950).pack(anchor="w")
        self.bar = ttk.Progressbar(shell, mode="determinate")
        self.bar.pack(fill="x", pady=(7, 12))
        self.tabs = ttk.Notebook(shell)
        self.tabs.pack(fill="both", expand=True)
        self.follow = ttk.Frame(self.tabs, padding=10)
        self.examples = ttk.Frame(self.tabs, padding=10)
        self.comparison = ttk.Frame(self.tabs, padding=10)
        self.strategies = ttk.Frame(self.tabs, padding=10)
        for page, title in [(self.follow, "Follow experiment"), (self.examples, "What the tests changed"),
                            (self.comparison, "Results and comparisons"), (self.strategies, "Learned strategies")]:
            self.tabs.add(page, text=title)
        nav = ttk.Frame(self.follow)
        nav.pack(fill="x", pady=(0,6))
        ttk.Button(nav, text="Previous update", command=lambda: self.browse(-1)).pack(side="left")
        ttk.Button(nav, text="Next update", command=lambda: self.browse(1)).pack(side="left", padx=4)
        ttk.Button(nav, text="Latest", command=self.latest).pack(side="left")
        self.jump_text = tk.StringVar()
        self.jump_box = ttk.Entry(nav, width=7, textvariable=self.jump_text, justify="right")
        self.jump_box.pack(side="left", padx=(15,2))
        self.jump_box.bind("<Return>", lambda _: self.jump())
        ttk.Button(nav, text="Go to record", command=self.jump).pack(side="left")
        self.sample_number = tk.StringVar()
        ttk.Label(nav, textvariable=self.sample_number).pack(side="right")
        self.story = readout(self.follow)
        self.story.configure(font=("Segoe UI", 11))
        self.story.tag_configure("label", font=("Segoe UI", 11, "bold"), spacing1=12)
        split = ttk.Panedwindow(self.examples, orient="vertical")
        split.pack(fill="both", expand=True)
        listbox, detail = ttk.Frame(split), ttk.Frame(split)
        split.add(listbox, weight=1)
        split.add(detail, weight=2)
        self.sample_table = tree(listbox, [("effect", "Effect", 145), ("domain", "Environment", 125),
                                 ("case", "Condition", 140), ("job", "Job", 65),
                                 ("horizon", "Jobs followed", 100), ("difference", "Net difference", 105)])
        self.sample_table.bind("<<TreeviewSelect>>", self.select_effect)
        self.effect_counts = tk.StringVar()
        ttk.Label(detail, textvariable=self.effect_counts, wraplength=920).pack(anchor="w", pady=(2,4))
        ttk.Button(detail, text="Inspect the recorded job", command=self.inspect_effect_job).pack(anchor="w")
        self.effect_body = readout(detail)
        result_split = ttk.Panedwindow(self.comparison, orient="vertical")
        result_split.pack(fill="both", expand=True)
        topline, metrics = ttk.Frame(result_split), ttk.Frame(result_split)
        result_split.add(topline, weight=2)
        result_split.add(metrics, weight=1)
        self.report = readout(topline)
        self.metrics = tree(metrics, [("m","Method",160),("domain","Environment",85),("case","Condition",95),
                            ("jobs","Jobs",60),("success","Correct",65),("net","Net / job",70),("fees","Test fees",70),
                            ("ms","p95 ms",66),("bytes","Learned bytes",84)])
        ttk.Label(self.strategies, text="Recorded strategy use early and late in each environment. "
                  "The mean return comes from jobs on which the strategy was actually used.", wraplength=920).pack(anchor="w", pady=5)
        self.strategy_table = tree(self.strategies, [("m","Method",135),("d","Environment",85),
                ("c","Condition",85),("s","Strategy",290),("n","Total",65),("early","Early",60),
                ("late","Late",60),("net","Mean return",85)])
        self.reset_source()

    def archive(self, stage):
        from stage2_viewer import Stage2Viewer
        top = tk.Toplevel(self.root)
        app = (Viewer if stage == 1 else Stage2Viewer)(top)
        # A live archive window owns its own session and controls.
        self.archives.append(app)

    def reset_source(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.stamps.clear()
        self.snapshot = {}
        self.recording = None
        self.history.clear()
        self.samples.clear()
        self.effect_counts.set("")
        self.history_pos = -1
        self.follow_latest = True
        self.verified = self.paused = False
        self.pause_button.configure(text="Pause view")
        self.pause_button.state(["!disabled"])
        self.directory = self.results / RUNS[self.run.get()]
        self.bar["value"] = 0
        self.status.set(f"{self.run.get()} · Waiting to start")
        self.progress.set("This window will update when the local study writes its first progress record.")
        self.sample_number.set("")
        put(self.story, [("What Baby is trying to learn",
              "Should she spend a test fee now, and how many future jobs should she consider before deciding? "
              "Each job earns a reward for a correct result and charges for the route and any tests.")])
        self.sample_table.delete(*self.sample_table.get_children())
        self.metrics.delete(*self.metrics.get_children())
        self.strategy_table.delete(*self.strategy_table.get_children())
        put(self.effect_body, [("Awaiting verified examples", "After replay, this page compares a paid test "
                               "with skipping it on the same sequence of jobs.")])
        put(self.report, [("Awaiting verification", "The registered comparison will appear here after the audit.")])
        self.tabs.select(self.follow)
        self.poll()

    def latest(self):
        self.follow_latest = True
        if self.history:
            self.history_pos = len(self.history)-1
            self.draw_story()

    def jump(self):
        if not self.history:
            return
        try:
            n = int(self.jump_text.get())
            if n < 1 or n > len(self.history):
                raise ValueError
        except ValueError:
            self.sample_number.set(f"Enter a record from 1 to {len(self.history):,}.")
            self.jump_box.focus_set()
            return
        self.follow_latest = False
        self.history_pos = n-1
        self.draw_story()

    def browse(self, move):
        if self.history:
            self.follow_latest = False
            self.history_pos = min(len(self.history)-1, max(0, self.history_pos+move))
            self.draw_story()

    def toggle_pause(self):
        self.paused = not self.paused
        self.pause_button.configure(text="Resume view" if self.paused else "Pause view")
        if self.paused:
            self.status.set(f"{self.run.get()} · View paused")
            self.progress.set("The study continues in its own process.")
        else:
            self.stamps.pop("live.json", None)
            self.stamps.pop("status.json", None)
            self.stamps.pop("audit.json", None)
            if self.timer is not None:
                self.root.after_cancel(self.timer)
            self.poll()

    def changed(self, name):
        path = self.directory / name
        try:
            stat = path.stat()
        except FileNotFoundError:
            return None
        signature = stat.st_mtime_ns, stat.st_size
        if self.stamps.get(name) == signature:
            return None
        result = load(path)
        self.stamps[name] = signature
        return result

    def poll(self):
        self.timer = None
        if not self.paused and self.recording is None and not self.verified:
            try:
                live = self.changed("live.json")
                if live is not None:
                    self.receive(live)
                state = self.changed("status.json")
                if state is not None:
                    status = state.get("state", state.get("status"))
                    if status == "complete" and not self.verified:
                        self.status.set(f"{self.run.get()} · Waiting for independent verification")
                    elif status in ("stopped", "failed", "interrupted"):
                        self.status.set(f"{self.run.get()} · Stopped")
                        self.progress.set(str(state.get("error", state.get("reason", status))))
                audit = self.changed("audit.json")
                if audit is not None:
                    self.finish(audit)
            except (OSError, ValueError, TypeError, KeyError) as exc:
                self.status.set(f"{self.run.get()} · Could not read evidence")
                self.progress.set(str(exc))
                self.stamps.pop("audit.json", None)
        self.timer = self.root.after(self.interval, self.poll)

    def receive(self, snapshot):
        is_development = self.run.get() == "Development rehearsal"
        if "development" in snapshot and snapshot["development"] != is_development:
            raise ValueError("The progress record belongs to a different experiment type.")
        self.snapshot = snapshot
        state = snapshot.get("state", "running")
        titles = {"running":"Running", "measured":"Measurements complete · Verifying results",
                  "verified":"Loading verified results", "stopped":"Stopped"}
        self.status.set(f"{self.run.get()} · {titles.get(state, label(state))}")
        total = snapshot.get("total_workers", 0)
        done = snapshot.get("completed_workers", 0)
        if total:
            self.bar["value"] = min(100, 100*done/total)
            self.progress.set(f"{done} of {total} measured runs finished.")
        elif state == "running":
            self.progress.set("Waiting for the first completed job.")
        if "job" not in snapshot or snapshot["job"] is None:
            return
        if self.history and snapshot == self.history[-1]:
            return
        self.history.append(snapshot)
        if len(self.history) > 300:
            self.history.pop(0)
            self.history_pos = max(0, self.history_pos-1)
        if self.follow_latest:
            self.history_pos = len(self.history)-1
        self.draw_story()

    def draw_story(self):
        row = self.history[self.history_pos]
        what = "Record" if self.recording else "Sampled update"
        self.sample_number.set(f"{what} {self.history_pos+1} of {len(self.history)}")
        put(self.story, evidence_story(row))

    def pick_recording(self):
        path = filedialog.askopenfilename(initialdir=self.directory/"traces", title="Open a Stage III job recording",
                                          filetypes=[("Job recording","*.jsonl.gz *.jsonl")])
        if path:
            self.open_recording(Path(path))

    def open_recording(self, path, job_key=None):
        opener = gzip.open if path.suffix == ".gz" else open
        try:
            with opener(path, "rt", encoding="utf-8-sig") as stream:
                rows = [json.loads(line) for line in stream if line.strip()]
            if not rows or any(not isinstance(r, dict) or "job" not in r for r in rows):
                raise ValueError("The file contains no Stage III job records.")
            position = 0
            if job_key is not None:
                position = next((i for i,r in enumerate(rows) if all(r.get(k)==v for k,v in job_key.items())), -1)
                if position < 0:
                    raise ValueError("That job is missing from the recording.")
        except (ValueError, OSError, EOFError) as exc:
            messagebox.showerror("Cannot open recording", str(exc))
            return
        self.recording = path
        self.pause_button.state(["disabled"])
        self.history, self.history_pos = rows, position
        self.follow_latest = False
        self.status.set(f"Recorded jobs · {path.name}")
        self.progress.set("Use Previous update and Next update to replay jobs. Follow run returns to the study.")
        self.bar["value"] = 0
        self.draw_story()
        self.tabs.select(self.follow)

    def finish(self, audit):
        if audit.get("status") != "passed":
            self.status.set(f"{self.run.get()} · Audit has not passed")
            return
        summary = load(self.directory / "summary.json")
        effects = load(self.directory / "effects.json")
        for name in ("summary", "effects"):
            expected = audit.get(f"{name}_sha256")
            if expected and expected != file_hash(self.directory / f"{name}.json"):
                raise ValueError(f"The audit hash does not match {name}.json.")
        self.pause_button.state(["disabled"])
        self.bar["value"] = 100
        self.status.set(f"{self.run.get()} · Verified results")
        self.progress.set("The local study and independent replay have finished.")
        decision = summary["decision"]
        accepted = decision["advance"]
        title = "Baby met the criteria for the infant stage." if accepted else "Baby remains a newborn."
        if self.run.get() == "Development rehearsal":
            title = "Development rehearsal finished. The formal experiment determines advancement."
        sections = [("Advancement decision", title)]
        comparisons = summary.get("comparisons", [])
        for row in sorted(comparisons, key=lambda r: r.get("control") != "strongest"):
            if not isinstance(row, dict):
                continue
            estimate = row.get("effect", row.get("difference"))
            if isinstance(estimate, (int,float)):
                text = f"Baby’s normalized net earnings differed by {100*estimate:+.2f} percentage points."
                interval = row.get("interval95")
                if isinstance(interval, list) and len(interval) == 2:
                    text += f" Paired 95% interval {100*interval[0]:+.2f} to {100*interval[1]:+.2f} points."
                key = row.get("control","comparison")
                control = "Strongest registered competitor" if key == "strongest" else METHODS.get(key,label(key))
                sections.append((f"{label(row.get('domain',''))} · {control}", text))
        transfer = summary.get("transfer")
        if isinstance(transfer, dict) and isinstance(transfer.get("effect"), (int,float)):
            delta = 100*transfer["effect"]
            sections.append(("Transfer to unfamiliar jobs", f"Retaining strategy learning changed the registered early-stream score by {delta:+.2f} percentage points compared with resetting it."))
        for r in summary.get("recovery_groups", []):
            if r.get("method") == "baby":
                sections.append((f"Recovery · {label(r['domain'])}",
                       f"Baby recovered after {r['recovered']} of {r['evaluable']} evaluable changes. "
                       f"The registered delay, including censored cases, averaged {units(r.get('restricted_mean'))} jobs."))
        tests = decision.get("tests", {})
        if isinstance(tests, dict):
            sections.extend([("Registered criteria", "\n".join(
                f"{'Passed' if v else 'Missed'} · {label(k)}" for k,v in tests.items()))] if tests else [])
        put(self.report, sections)
        self.metrics.delete(*self.metrics.get_children())
        for g in summary.get("groups", []):
            self.metrics.insert("", "end", values=(METHODS.get(g["method"],g["method"]),g["domain"],label(g["condition"]),
                                g["jobs"],f"{100*g['success_rate']:.1f}%",units(g.get("net_mean")),
                                units(g.get("probe_fees")),units(g.get("decision_p95_ms")),g.get("learned_bytes","—")))
        self.strategy_table.delete(*self.strategy_table.get_children())
        for g in summary.get("learning", []):
            self.strategy_table.insert("", "end", values=(METHODS.get(g["method"],g["method"]),g["domain"],
                    label(g["condition"]),strategy(g["strategy"]),g["count"],g["early"],g["late"],units(g["mean_realized"])))
        self.samples = effects.get("samples", [])
        self.sample_table.delete(*self.sample_table.get_children())
        by_type = {}
        for i,row in enumerate(self.samples):
            by_type.setdefault(effect_type(row), []).append(i)
        self.effect_counts.set("Selected investigations at 12 jobs · " +
             " · ".join(f"{kind}: {len(rows):,}" for kind,rows in by_type.items()))
        # Show the first registered example of each class before the others.
        indices = [ns[0] for ns in by_type.values()] + [i for ns in by_type.values() for i in ns[1:]]
        for i in indices:
            row = self.samples[i]
            self.sample_table.insert("", "end", iid=str(i), values=(effect_type(row),row["domain"],label(row["condition"]),
                        row["job"],12,units(row["horizons"].get("12",{}).get("difference"))))
        if indices:
            self.sample_table.selection_set(str(indices[0]))
            self.select_effect()
        else:
            put(self.effect_body,[("Matched replays","The audit recorded no eligible paid investigations.")])
        self.verified = True
        self.tabs.select(self.comparison)

    def select_effect(self, _event=None):
        selected = self.sample_table.selection()
        if selected:
            record = self.samples[int(selected[0])]
            sections = [("Verified investigation",where(record)),
                        ("Strategy used",strategy(record.get("strategy"))),
                        ("How the audit tested its value","The verifier skipped the paid tests on this one job, then let the policy choose again on the same subsequent jobs. Both runs paid their own costs.")]
            meaning = {"Helpful":"The paid run finished with higher net earnings.",
                       "Wasteful":"Net earnings fell while downstream choices stayed the same.",
                       "Harmful":"Net earnings fell and downstream choices changed.",
                       "Tie":"The two runs ended with the same net earnings."}
            for key, score in sorted(record["horizons"].items(), key=lambda pair:int(pair[0])):
                sections.append((f"After {key} job{'s' if key!='1' else ''}",
                    f"Paid run earned {units(score['actual'])} net. Skipping earned {units(score['alternative'])}. Difference {units(score['difference'])}."))
            st = effect_type(record)
            if st in meaning:
                sections.append((f"{st} over 12 jobs",meaning[st]))
            put(self.effect_body, sections)

    def inspect_effect_job(self):
        selected = self.sample_table.selection()
        if selected:
            row = self.samples[int(selected[0])]
            path = self.directory/"traces"/f"{row['seed']}-{row['method']}.jsonl.gz"
            self.open_recording(path, {k:row[k] for k in ("seed","method","domain","condition","job")})

    def close(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        for app in self.archives:
            if app.root.winfo_exists():
                app.close()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rehearsal", action="store_true", help="follow the separate development run")
    args = parser.parse_args()
    root = tk.Tk()
    app = FollowWindow(root)
    if args.rehearsal:
        app.run.set("Development rehearsal")
        app.reset_source()
    root.mainloop()


if __name__ == "__main__":
    main()
