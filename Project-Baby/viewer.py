"""Desktop viewer for Project Baby. Run python viewer.py from any directory."""

import argparse
import gzip
import json
import os
import shutil
import tempfile
import time
import tkinter as tk
from collections import Counter, deque
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


ROOT = Path(__file__).resolve().parent
OFFICIAL = ROOT / "results" / "official"
PAGE = 80


def show(value):
    if isinstance(value, str):
        return value
    return json.dumps(value, indent=2, ensure_ascii=False)


def short(value, limit=120):
    text = " ".join(show(value).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def traces(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            if line.strip():
                record = json.loads(line)
                if not isinstance(record, dict) or "action" not in record:
                    raise ValueError(f"Line {number} does not contain an action record")
                yield record


class TraceStore:
    """Spool events to a temporary file; index only the start of each page."""

    def __init__(self):
        self.stream = tempfile.TemporaryFile("w+b")
        self.offsets = []
        self.count = 0
        self.outcomes = Counter()
        self.changes = deque(maxlen=100)
        self.memory = deque(maxlen=120)

    def append(self, event):
        data = json.dumps(event, ensure_ascii=False, allow_nan=False).encode("utf-8") + b"\n"
        self.stream.seek(0, os.SEEK_END)
        if self.count % PAGE == 0:
            self.offsets.append(self.stream.tell())
        self.stream.write(data)
        self.count += 1
        terminal = event.get("outcome", {}).get("ended")
        if terminal or isinstance(event.get("success"), bool):
            key = (event.get("method"), event.get("domain"), event.get("stage"), event.get("success"))
            self.outcomes[key] += 1
        changes = event.get("change") or []
        if isinstance(changes, str):
            changes = [changes]
        for change in changes:
            self.changes.append((self.count, show(change)))
        size = event.get("learned_bytes")
        if isinstance(size, (float, int)):
            self.memory.append((self.count, size))

    def page(self, index):
        if index < 0 or index >= len(self.offsets):
            return []
        self.stream.seek(self.offsets[index])
        events = []
        for _ in range(PAGE):
            line = self.stream.readline()
            if not line:
                break
            events.append(json.loads(line))
        return events

    def save(self, path):
        """Replace only on successful copy. The current experiment can continue."""
        self.stream.seek(0)
        path = Path(path)
        draft = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
                draft = Path(out.name)
                shutil.copyfileobj(self.stream, out)
            os.replace(draft, path)
        finally:
            if draft is not None:
                draft.unlink(missing_ok=True)

    def close(self):
        self.stream.close()


class Session:
    def __init__(self, source):
        self.source = source
        self.trace = TraceStore()
        self.iterator = None
        self.state = "Ready"

    def start(self):
        if self.state == "Ready":
            self.iterator = iter(self.source())
        elif self.state != "Paused":
            return
        self.state = "Running"

    def pause(self):
        if self.state == "Running":
            self.state = "Paused"

    def step(self):
        if self.state != "Running":
            return None
        try:
            event = next(self.iterator)
        except StopIteration:
            self.stop("Complete")
            return None
        self.trace.append(event)
        return event

    def stop(self, state="Stopped"):
        if self.iterator is not None:
            close = getattr(self.iterator, "close", None)
            if close:
                close()
        self.iterator = None
        self.state = state

    def reset(self):
        self.stop("Ready")
        self.trace.close()
        self.trace = TraceStore()

    def close(self):
        self.stop()
        self.trace.close()


def tree(parent, cols, heights=9):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True)
    table = ttk.Treeview(frame, show="headings", columns=[c[0] for c in cols],
                         height=heights, selectmode="browse")
    scroll = ttk.Scrollbar(frame, command=table.yview)
    table.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    table.pack(fill="both", expand=True)
    for key, title, width in cols:
        table.heading(key, text=title)
        table.column(key, width=width, minwidth=40)
    return table


def readout(parent):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True)
    body = tk.Text(frame, wrap="word", height=5, width=32, padx=10, pady=6,
                   font=("TkDefaultFont", 10), relief="flat", state="disabled")
    scroll = ttk.Scrollbar(frame, command=body.yview)
    body.configure(yscrollcommand=scroll.set)
    body.tag_configure("label", font=("TkDefaultFont", 10, "bold"), spacing1=7)
    scroll.pack(side="right", fill="y")
    body.pack(fill="both", expand=True)
    return body


def put(body, sections):
    body.configure(state="normal")
    body.delete("1.0", "end")
    for title, value in sections:
        body.insert("end", title + "\n", "label")
        body.insert("end", show(value) + "\n")
    body.configure(state="disabled")


class Viewer:
    def __init__(self, root, source=None, official=OFFICIAL):
        self.root = root
        self.official = Path(official)
        self.root.title("Project Baby · Experiment viewer")
        self.root.geometry("1150x760")
        self.root.minsize(820, 550)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.seed = tk.StringVar(value="11")
        self.speed = tk.StringVar(value="4 actions/s")
        self.live = source or self.demo
        self.trace_path = None
        self.session = Session(self.live)
        self.page_no = 0
        self.page_events = []
        self.follow = tk.BooleanVar(value=True)
        self.status = tk.StringVar()
        self.context = tk.StringVar()
        self.source_label = tk.StringVar(value="Live local experiment")
        self.page_label = tk.StringVar()
        self.tick_id = None
        shell = ttk.Frame(root, padding=12)
        shell.pack(fill="both", expand=True)
        tools = ttk.Frame(shell)
        tools.pack(fill="x")
        self.buttons = {}
        for label, cmd in [("Start", self.start), ("Pause", self.pause), ("Stop", self.stop),
                           ("Reset", self.reset), ("Save trace…", self.save)]:
            btn = ttk.Button(tools, text=label, command=cmd)
            btn.pack(side="left", padx=(0, 5))
            self.buttons[label] = btn
        ttk.Label(tools, text="Seed").pack(side="left", padx=(12, 3))
        self.seed_entry = ttk.Entry(tools, textvariable=self.seed, width=9)
        self.seed_entry.pack(side="left")
        ttk.Combobox(tools, state="readonly", textvariable=self.speed, width=13,
                     values=["1 action/s", "4 actions/s", "20 actions/s", "Fast"]).pack(side="left", padx=6)
        ttk.Button(tools, text="Open trace…", command=self.open_trace).pack(side="right")
        ttk.Button(tools, text="Live experiment", command=self.use_live).pack(side="right", padx=5)
        strip = ttk.Frame(shell, padding=(0, 8))
        strip.pack(fill="x")
        ttk.Label(strip, textvariable=self.source_label).pack(side="left")
        ttk.Label(strip, textvariable=self.status).pack(side="right")
        tabs = self.tabs = ttk.Notebook(shell)
        tabs.pack(fill="both", expand=True)
        self.behavior = ttk.Frame(tabs, padding=8)
        self.learning = ttk.Frame(tabs, padding=8)
        self.results = ttk.Frame(tabs, padding=8)
        for item, label in [(self.behavior, "Actions and observations"), (self.learning, "Learning"),
                            (self.results, "Formal results")]:
            tabs.add(item, text=label)
        self.make_behavior()
        self.make_learning()
        self.make_results()
        self.refresh()
        default = self.official / "summary.json"
        if default.is_file():
            self.load_results(default)

    def demo(self):
        from engine import demo
        return demo(int(self.seed.get()))

    def make_behavior(self):
        row = ttk.Frame(self.behavior)
        row.pack(fill="x", pady=(0, 6))
        ttk.Label(row, textvariable=self.context).pack(side="left")
        ttk.Checkbutton(row, text="Follow latest", variable=self.follow,
                        command=self.refresh).pack(side="right")
        ttk.Button(row, text="Next page", command=lambda: self.go_page(1)).pack(side="right", padx=(2, 10))
        ttk.Label(row, textvariable=self.page_label).pack(side="right", padx=5)
        ttk.Button(row, text="Previous page", command=lambda: self.go_page(-1)).pack(side="right")
        panes = ttk.Panedwindow(self.behavior, orient="horizontal")
        panes.pack(fill="both", expand=True)
        left = ttk.Labelframe(panes, text="Action history")
        right = ttk.Labelframe(panes, text="Selected action")
        panes.add(left, weight=1)
        panes.add(right, weight=1)
        self.action_table = tree(left, [("index", "#", 45), ("episode", "Episode", 60),
                                        ("action", "Action", 150), ("stage", "Stage", 120)])
        self.action_table.bind("<<TreeviewSelect>>", self.select)
        self.action_table.bind("<Button-1>", self.inspect_history)
        self.action_table.bind("<KeyPress-Up>", lambda _: self.follow.set(False))
        self.action_table.bind("<KeyPress-Down>", lambda _: self.follow.set(False))
        self.detail = readout(right)

    def make_learning(self):
        self.learning_summary = tk.StringVar(value="")
        ttk.Label(self.learning, textvariable=self.learning_summary).pack(anchor="w")
        graph_box = ttk.Labelframe(self.learning, text="Learned memory · bytes")
        graph_box.pack(fill="x", pady=6)
        self.graph = tk.Canvas(graph_box, height=120, background="white", highlightthickness=0)
        self.graph.pack(fill="x")
        self.graph.bind("<Configure>", lambda _: self.draw_memory())
        pane = ttk.Panedwindow(self.learning, orient="horizontal")
        pane.pack(fill="both", expand=True)
        scores = ttk.Labelframe(pane, text="Recorded terminal outcomes")
        discoveries = ttk.Labelframe(pane, text="Most recent rule changes")
        pane.add(scores, weight=1)
        pane.add(discoveries, weight=1)
        self.scores = tree(scores, [("method", "Method", 95), ("domain", "Environment", 90),
                                    ("stage", "Stage", 90), ("won", "Success / total", 90)])
        self.discovery = readout(discoveries)

    def make_results(self):
        row = ttk.Frame(self.results)
        row.pack(fill="x", pady=(0, 8))
        ttk.Button(row, text="Open summary…", command=self.open_results).pack(side="left")
        self.result_path = tk.StringVar(value="Choose a completed experiment summary.")
        ttk.Label(row, textvariable=self.result_path).pack(side="left", padx=6)
        pane = ttk.Panedwindow(self.results, orient="vertical")
        pane.pack(fill="both", expand=True)
        metrics = ttk.Labelframe(pane, text="Measured performance by stage")
        details = ttk.Labelframe(pane, text="Qualification, paired comparisons and resources")
        pane.add(metrics, weight=1)
        pane.add(details, weight=1)
        self.group_table = tree(metrics, [
            ("method", "Method", 120), ("stage", "Stage", 140), ("env", "Domain", 100),
            ("n", "Episodes", 65), ("success", "Success", 72), ("feasible", "Feasible success", 92),
            ("abstain", "Abstained", 76), ("cost", "Probe cost / ep.", 95),
            ("p95", "p95 ms", 68), ("mem", "Peak learned B", 100)])
        self.summary_text = readout(details)

    def open_results(self):
        path = filedialog.askopenfilename(title="Open experiment summary", initialdir=self.official,
                                          filetypes=[("Summary", "*.json")])
        if path:
            self.load_results(Path(path))

    def load_results(self, path):
        try:
            with path.open(encoding="utf-8-sig") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("The summary must contain a JSON object")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Cannot read summary", str(exc))
            return
        self.result_path.set(str(path))
        if self.group_table.get_children():
            self.group_table.delete(*self.group_table.get_children())
        for group in data.get("groups", []):
            def metric(key, fmt):
                value = group.get(key)
                return format(value, fmt) if isinstance(value, (int, float)) else "—"
            self.group_table.insert("", "end", values=(
                group.get("method", ""), group.get("stage", ""), group.get("domain", ""),
                metric("episodes", ",d"), metric("success_rate", ".1%"), metric("feasible_success_rate", ".1%"),
                metric("abstain_rate", ".1%"), metric("probe_cost_mean", ".3g"),
                metric("decision_p95_ms", ".3g"), metric("peak_learned_bytes", ",d")))
        sections = [(key.replace("_", " ").capitalize(), data[key]) for key in
                    ("protocol", "qualification", "comparative_gate_passed", "comparisons",
                     "controller_gate", "resources", "drift_by_scenario", "inference") if key in data]
        put(self.summary_text, sections or [(k, v) for k, v in data.items() if k != "groups"])

    def open_trace(self):
        trace_dir = self.official / "traces"
        path = filedialog.askopenfilename(title="Open recorded action trace",
                                          initialdir=trace_dir if trace_dir.is_dir() else self.official,
                                          filetypes=[("Action trace", "*.jsonl *.jsonl.gz"), ("All files", "*.*")])
        if path:
            self.load_trace(Path(path))

    def load_trace(self, path):
        self.cancel()
        self.session.close()
        self.trace_path = path
        self.session = Session(lambda: traces(path))
        self.source_label.set(f"Recorded trace · {path.name}")
        self.clear_display()
        self.tabs.select(self.behavior)
        self.start()

    def use_live(self):
        self.cancel()
        self.session.close()
        self.session = Session(self.live)
        self.trace_path = None
        self.source_label.set("Live local experiment")
        self.clear_display()
        self.tabs.select(self.behavior)

    def save(self):
        if self.session.trace.count == 0:
            return
        path = filedialog.asksaveasfilename(title="Save recorded actions", defaultextension=".jsonl",
                                            initialfile="baby-trace.jsonl", filetypes=[("Action trace", "*.jsonl")])
        if path:
            if self.trace_path and Path(path).resolve() == self.trace_path.resolve():
                messagebox.showerror("Choose a separate file", "This file is the experiment playback source.")
                return
            try:
                self.session.trace.save(path)
            except OSError as exc:
                messagebox.showerror("Cannot save trace", str(exc))
                return
            self.status.set(f"Saved {self.session.trace.count:,} actions to {Path(path).name}")

    def cancel(self):
        if self.tick_id is not None:
            self.root.after_cancel(self.tick_id)
            self.tick_id = None

    def start(self):
        self.cancel()
        try:
            self.session.start()
            self.tick()
        except (ImportError, OSError, ValueError) as exc:
            self.stop()
            messagebox.showerror("Cannot start experiment", str(exc))

    def tick(self):
        self.tick_id = None
        if self.session.state != "Running":
            return
        speed = self.speed.get()
        until = time.perf_counter() + (0.016 if speed == "Fast" else 0)
        try:
            while True:
                self.session.step()
                if self.session.state != "Running" or time.perf_counter() >= until:
                    break
        except Exception as exc:
            self.stop()
            messagebox.showerror("Experiment interrupted", f"{type(exc).__name__} · {exc}")
            return
        self.refresh()
        if self.session.state == "Running":
            delay = {"1 action/s": 1000, "4 actions/s": 250, "20 actions/s": 50, "Fast": 10}[speed]
            self.tick_id = self.root.after(delay, self.tick)

    def pause(self):
        self.cancel()
        self.session.pause()
        self.refresh()

    def stop(self):
        self.cancel()
        self.session.stop()
        self.refresh()

    def reset(self):
        self.cancel()
        self.session.reset()
        self.clear_display()

    def clear_display(self):
        self.page_no = 0
        self.follow.set(True)
        self.refresh()

    def go_page(self, delta):
        self.follow.set(False)
        self.page_no = min(max(0, self.page_no + delta), max(0, len(self.session.trace.offsets) - 1))
        self.refresh()

    def refresh(self):
        store = self.session.trace
        state = self.session.state
        enabled = {"Start": state in ("Ready", "Paused"), "Pause": state == "Running",
                   "Stop": state in ("Paused", "Running"), "Reset": True, "Save trace…": store.count > 0}
        for label, btn in self.buttons.items():
            btn.state(["!disabled" if enabled[label] else "disabled"])
        self.seed_entry.state(["!disabled" if state == "Ready" and self.trace_path is None else "disabled"])
        self.status.set(f"{state} · {store.count:,} actions")
        if self.follow.get():
            self.page_no = max(0, len(store.offsets) - 1)
        previous = self.action_table.selection()
        self.page_events = store.page(self.page_no)
        children = self.action_table.get_children()
        if children:
            self.action_table.delete(*children)
        for pos, event in enumerate(self.page_events):
            idx = self.page_no * PAGE + pos + 1
            self.action_table.insert("", "end", iid=str(idx), values=(idx, event.get("episode"),
                                     short(event.get("action"), 60), event.get("stage")))
        self.page_label.set(f"{self.page_no + 1 if store.count else 0} / {len(store.offsets)}")
        if self.page_events:
            ids = self.action_table.get_children()
            choice = ids[-1] if self.follow.get() else (previous[0] if previous and previous[0] in ids else ids[0])
            self.action_table.selection_set(choice)
            self.action_table.see(choice)
            self.select()
        else:
            self.context.set("Start a live experiment or open a recorded trace.")
            put(self.detail, [])
        self.learning_summary.set(f"{store.count:,} recorded actions · {sum(store.outcomes.values()):,} terminal outcomes")
        if self.scores.get_children():
            self.scores.delete(*self.scores.get_children())
        for method, domain, stage in dict.fromkeys(key[:3] for key in store.outcomes):
            wins = store.outcomes[method, domain, stage, True]
            total = wins + store.outcomes[method, domain, stage, False] + store.outcomes[method, domain, stage, None]
            self.scores.insert("", "end", values=(method, domain, stage, f"{wins} / {total}"))
        put(self.discovery, [(f"Action {n:,}", rule) for n, rule in reversed(store.changes)])
        self.draw_memory()

    def select(self, _event=None):
        selected = self.action_table.selection()
        if not selected:
            return
        idx = int(selected[0])
        pos = (idx - 1) % PAGE
        if pos >= len(self.page_events):
            return
        event = self.page_events[pos]
        self.context.set(short(" · ".join(short(event[k]) for k in ("domain", "scenario", "goal") if k in event), 68))
        labels = [("goal", "Objective"), ("observation", "Public observation"), ("action", "Action"),
                  ("outcome", "Observed outcome"), ("reason", "Recorded decision evidence"),
                  ("change", "Learned or revised"), ("learned_bytes", "Learned memory (bytes)"),
                  ("success", "Terminal success")]
        sections = [(label, event[k]) for k, label in labels if k in event and event[k] is not None]
        other = {k: v for k, v in event.items() if k not in {key for key, _ in labels}}
        if other:
            sections.append(("Record context", other))
        put(self.detail, sections)

    def inspect_history(self, event):
        if self.action_table.identify_row(event.y):
            self.follow.set(False)

    def draw_memory(self):
        graph = self.graph
        graph.delete("all")
        samples = self.session.trace.memory
        if not samples:
            graph.create_text(10, 18, anchor="w", text="Awaiting a recorded memory measurement.")
            return
        width = max(graph.winfo_width(), 200)
        lo, hi = min(y for _, y in samples), max(y for _, y in samples)
        first, last = samples[0][0], samples[-1][0]
        pts = [(75 + (n - first) * (width - 88) / max(1, last - first),
                77 - (mem - lo) * 58 / max(1, hi - lo)) for n, mem in samples]
        graph.create_text(64, 18 if lo != hi else 77, anchor="e", text=f"{hi:,}")
        if lo != hi:
            graph.create_text(64, 77, anchor="e", text=f"{lo:,}")
        graph.create_line(70, 84, width - 12, 84, fill="#89939c")
        if len(pts) > 1:
            graph.create_line(*[x for pair in pts for x in pair], fill="#28645a", width=2)
        graph.create_oval(pts[-1][0] - 2, pts[-1][1] - 2, pts[-1][0] + 2, pts[-1][1] + 2, fill="#28645a")
        graph.create_text(75, 100, anchor="w", text=f"Action {first:,}")
        if first != last:
            graph.create_text(width - 12, 100, anchor="e", text=f"Action {last:,}")

    def close(self):
        self.cancel()
        self.session.close()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, help="play a recorded JSONL action trace")
    parser.add_argument("--summary", type=Path, help="open a formal JSON result summary")
    args = parser.parse_args()
    root = tk.Tk()
    app = Viewer(root)
    if args.summary:
        app.load_results(args.summary)
        app.tabs.select(app.results)
    if args.trace:
        app.load_trace(args.trace)
    root.mainloop()


if __name__ == "__main__":
    main()
