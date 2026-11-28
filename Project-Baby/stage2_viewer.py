"""Local desktop viewer for Baby's investigation study and Stage I archive."""

import argparse
import hashlib
import json
import tkinter as tk
from array import array
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from viewer import OFFICIAL, PAGE, ROOT, Viewer, put, readout, short, tree


OFFICIAL_II = ROOT / "stage2" / "results" / "official"
JOB_KEYS = ("seed", "method", "domain", "scenario", "episode")
STUDY_COLUMNS = [
    ("method", "Method", 105), ("domain", "Domain", 72), ("stage", "Condition", 110),
    ("episodes", "Jobs", 53), ("success_rate", "Success", 65), ("probe_rate", "Probed", 65),
    ("probe_fee_total", "Probe fees", 75), ("net_mean", "Net / job", 75),
    ("recovery_delay", "Recovery delay", 95), ("retention_error", "Retention error", 92),
    ("decision_p95_ms", "p95 ms", 68), ("peak_learned_bytes", "Learned peak B", 92)]


def number(value, fmt=".3g"):
    if value is None:
        return "—"
    return format(value, fmt) if isinstance(value, (float, int)) else str(value)


class Stage2Viewer(Viewer):
    def __init__(self, root, source=None, official=OFFICIAL_II, first_official=OFFICIAL):
        self.stage_number = 2
        self.directories = {1: Path(first_official), 2: Path(official)}
        self.stage2_source = source
        self.observed_store = None
        self.processed = 0
        self.choices = array("Q")
        self.choice_pos = 0
        self.matched = {}
        super().__init__(root, official=official)
        self.make_investigations()
        self.add_stage_menu()
        self.set_live_label()
        self.refresh()
        self.tabs.select(self.investigations)

    def demo(self):
        if self.stage_number == 1:
            return super().demo()
        if self.stage2_source is not None:
            return self.stage2_source()
        from stage2.study import demo
        return demo(int(self.seed.get()))

    def add_stage_menu(self):
        bar = tk.Menu(self.root)
        for stage, name in [(2, "Stage II · Investigations"), (1, "Stage I · Planning")]:
            options = tk.Menu(bar, tearoff=False)
            options.add_command(label="Live experiment", command=lambda n=stage: self.choose_stage(n))
            options.add_command(label="Open recorded trace…", command=lambda n=stage: self.choose_trace(n))
            options.add_command(label="Formal results", command=lambda n=stage: self.choose_results(n))
            bar.add_cascade(label=name, menu=options)
        self.root.configure(menu=bar)

    def choose_stage(self, stage):
        self.stage_number = stage
        self.official = self.directories[stage]
        self.use_live()

    def set_live_label(self):
        tag = "Stage II · Live investigation" if self.stage_number == 2 else "Stage I · Live planning"
        self.root.title("Project Baby · Experiment viewer")
        self.source_label.set(tag)

    def use_live(self):
        self.matched = {}
        super().use_live()
        self.set_live_label()
        if self.stage_number == 2:
            self.tabs.select(self.investigations)

    def choose_results(self, stage):
        path = self.directories[stage] / "summary.json"
        if path.is_file():
            self.load_results(path)
            self.tabs.select(self.results)
        else:
            messagebox.showinfo("Formal results", f"No completed summary at {path}")

    def choose_trace(self, stage):
        path = filedialog.askopenfilename(title="Open recorded action trace",
                initialdir=self.directories[stage] / "traces",
                filetypes=[("Action trace", "*.jsonl *.jsonl.gz"), ("All files", "*.*")])
        if path:
            self.load_trace(Path(path))

    def load_trace(self, path):
        self.matched = {}
        official = self.directories[2].resolve()
        evidence = official / "effects.json"
        audited = official / "audit.json"
        if path.resolve().parent == official / "traces" and evidence.is_file() and audited.is_file():
            try:
                expected = json.loads(audited.read_text(encoding="utf-8"))["trace_hashes"].get(path.name)
                if expected == hashlib.sha256(path.read_bytes()).hexdigest():
                    samples = json.loads(evidence.read_text(encoding="utf-8-sig"))["samples"]
                    self.matched = {tuple(row[k] for k in JOB_KEYS) + (row["kind"],): row for row in samples}
            except (ValueError, KeyError, TypeError, OSError) as exc:
                messagebox.showerror("Cannot load matched effects", f"{evidence}\n{exc}")
        super().load_trace(path)
        if len(self.choices):
            self.tabs.select(self.investigations)

    def make_investigations(self):
        self.investigations = ttk.Frame(self.tabs, padding=8)
        self.tabs.insert(1, self.investigations, text="Investigations")
        row = ttk.Frame(self.investigations)
        row.pack(fill="x", pady=(0, 7))
        self.choice_status = tk.StringVar()
        ttk.Label(row, textvariable=self.choice_status).pack(side="left")
        self.latest = tk.BooleanVar(value=True)
        ttk.Checkbutton(row, text="Follow latest choice", variable=self.latest,
                        command=self.draw_choice).pack(side="right")
        ttk.Button(row, text="Next", command=lambda: self.move_choice(1)).pack(side="right", padx=4)
        ttk.Button(row, text="Previous", command=lambda: self.move_choice(-1)).pack(side="right")
        ttk.Button(row, text="Show action record", command=self.show_raw_choice).pack(side="right", padx=10)
        pane = ttk.Panedwindow(self.investigations, orient="vertical")
        pane.pack(fill="both", expand=True)
        proposals = ttk.Labelframe(pane, text="Investigations considered before acting")
        evidence = ttk.Labelframe(pane, text="Choice, evidence and observed task outcome")
        pane.add(proposals, weight=1)
        pane.add(evidence, weight=2)
        self.proposals = tree(proposals, [
            ("badge", "Reader", 130), ("p", "Estimated P(live)", 145), ("n", "Evidence count", 145),
            ("cost", "Probe fee", 95), ("gain", "Estimated benefit", 165),
            ("net", "Estimated net benefit", 155), ("choice", "Selected", 75)], heights=4)
        self.choice_detail = readout(evidence)

    def refresh(self):
        super().refresh()
        if not hasattr(self, "choice_detail"):
            return
        store = self.session.trace
        if self.observed_store is not store:
            self.observed_store = store
            self.processed = self.choice_pos = 0
            self.choices = array("Q")
            self.latest.set(True)
        while self.processed < store.count:
            page = store.page(self.processed // PAGE)
            for event in page[self.processed % PAGE:]:
                self.processed += 1
                if event.get("kind") == "investigation":
                    self.choices.append(self.processed)
        self.draw_choice()

    def at(self, action_number):
        page, position = divmod(action_number - 1, PAGE)
        return self.session.trace.page(page)[position]

    def move_choice(self, direction):
        self.latest.set(False)
        self.choice_pos = max(0, min(len(self.choices) - 1, self.choice_pos + direction))
        self.draw_choice()

    def show_raw_choice(self):
        if self.choices:
            action = self.choices[self.choice_pos]
            self.follow.set(False)
            self.page_no = (action - 1) // PAGE
            super().refresh()
            self.action_table.selection_set(str(action))
            self.action_table.see(str(action))
            self.select()
            self.tabs.select(self.behavior)

    def draw_choice(self):
        self.proposals.delete(*self.proposals.get_children())
        if not self.choices:
            self.choice_status.set("Awaiting a recorded investigation decision.")
            put(self.choice_detail, [])
            return
        if self.latest.get():
            self.choice_pos = len(self.choices) - 1
        action_number = self.choices[self.choice_pos]
        choice = self.at(action_number)
        reason = choice["reason"]
        selected = reason.get("selected")
        context = " · ".join(str(choice[k]) for k in ("method", "domain", "scenario", "episode") if k in choice)
        self.choice_status.set(f"Choice {self.choice_pos+1:,} / {len(self.choices):,} · {short(context, 62)}")
        for item in reason.get("candidates", []):
            badge = item["badge"]
            self.proposals.insert("", "end", values=(
                badge, number(item.get("probability"), ".2%"), number(reason.get("evidence", {}).get(badge)),
                number(reason.get("probe_fee")), number(item.get("expected_benefit")), number(item.get("net_benefit")),
                "Yes" if selected == badge else ""))
        sections = [("Action", choice.get("action")), ("Scheduling policy", reason.get("policy")), ("Estimate before acting",
                     {k: reason[k] for k in ("expected_benefit", "probe_fee", "net_benefit", "hazards") if k in reason}),
                    ("Observed investigation outcome", choice.get("outcome"))]
        if choice.get("change"):
            sections.append(("Belief changes after the investigation", choice["change"]))
        # Only inspect later records that have already been displayed or captured.
        # A saved prefix ending at the proposal has no downstream result.
        end = (self.choices[self.choice_pos+1] if self.choice_pos+1 < len(self.choices)
               else self.processed+1)
        for action in range(action_number + 1, end):
            event = self.at(action)
            if event.get("kind") == "production" and all(event.get(k) == choice.get(k) for k in (*JOB_KEYS, "stage")):
                sections.append((f"Observed job outcome · action {action:,} · {event['action']}", event.get("outcome")))
                if event.get("change"):
                    sections.append(("Belief changes from task feedback", event["change"]))
                self.add_effect(sections, event)
        self.add_effect(sections, choice)
        sections.append(("Public task before the choice", choice.get("observation")))
        put(self.choice_detail, [(k, v) for k, v in sections if v is not None])

    def add_effect(self, sections, event):
        if event.get("stage") != "online":
            return
        key = tuple(event.get(k) for k in JOB_KEYS) + (event["kind"],)
        effect = self.matched.get(key)
        if effect:
            alternative = "omit this probe" if event["kind"] == "investigation" else "withhold this route feedback"
            sections.append((f"Matched offline replay · {alternative}", {
                "horizon": effect["horizon"], "recorded net": effect["actual_net"],
                "alternative net": effect["alternative_net"], "difference": effect["difference"]}))

    def make_results(self):
        super().make_results()
        self.classic_columns = [(k, self.group_table.heading(k, "text"), self.group_table.column(k, "width"))
                                for k in self.group_table["columns"]]

    def set_result_columns(self, columns):
        self.group_table.delete(*self.group_table.get_children())
        self.group_table.configure(columns=[k for k, _, _ in columns])
        for key, label, width in columns:
            self.group_table.heading(key, text=label)
            self.group_table.column(key, width=width, minwidth=40)

    def load_results(self, path):
        try:
            with path.open(encoding="utf-8-sig") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("The summary must contain a JSON object")
        except (ValueError, OSError) as exc:
            messagebox.showerror("Cannot read summary", str(exc))
            return
        if "decision" not in data:
            self.set_result_columns(self.classic_columns)
            return super().load_results(path)
        self.result_path.set(str(path))
        self.set_result_columns(STUDY_COLUMNS)
        for group in data.get("groups", []):
            cells = []
            for key, _, _ in STUDY_COLUMNS:
                fmt = ".1%" if key in ("probe_rate", "success_rate") else ",g"
                cells.append(number(group.get(key), fmt))
            self.group_table.insert("", "end", values=cells)
        sections = [(key.replace("_", " ").capitalize(), data[key]) for key in
                    ("decision", "comparisons", "resources") if key in data]
        put(self.summary_text, sections)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, help="play an action trace from either stage")
    parser.add_argument("--summary", type=Path, help="display a study summary")
    args = parser.parse_args()
    root = tk.Tk()
    app = Stage2Viewer(root)
    if args.summary:
        app.load_results(args.summary)
        app.tabs.select(app.results)
    if args.trace:
        app.load_trace(args.trace)
    root.mainloop()


if __name__ == "__main__":
    main()
