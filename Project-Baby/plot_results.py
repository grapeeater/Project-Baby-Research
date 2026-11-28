"""Plot a completed local study with ReportLab Graphics and pypdfium2."""
import argparse
import json
import math
from pathlib import Path

SOURCE = ("cold", "lesson32", "lesson128", "lesson384")
TARGET = ("parcel", "parser", "drift_before", "drift_after")
METHODS = {"baby": "Baby", "cache": "ordinary cache", "fresh": "fresh search", "gru": "GRU + cache"}


def render(folder):
    folder = Path(folder)
    status = folder / "status.json"
    if not status.exists() or json.loads(status.read_text(encoding="utf-8"))["state"] != "complete":
        raise ValueError("Rendering requires a completed study.")
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))

    import pypdfium2 as pdfium
    from reportlab.graphics import renderPDF
    from reportlab.graphics.charts.lineplots import LinePlot
    from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
    from reportlab.lib.colors import HexColor, white

    colors = [HexColor(v) for v in ("#116a74", "#aa4c29", "#675998", "#65732e")]
    ink, gray, grid = [HexColor(v) for v in ("#142f41", "#4a6270", "#dce3e7")]
    figure = Drawing(820, 537)
    figure.add(Rect(0, 0, 820, 537, fillColor=white, strokeColor=None))

    def label(x, y, content, size=9, anchor="start", bold=False, color=ink):
        figure.add(String(x, y, content, textAnchor=anchor, fontSize=size,
                          fontName="Helvetica-Bold" if bold else "Helvetica", fillColor=color))

    def line(x1, y1, x2, y2, color, width=1, dashed=False):
        stroke = Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=width)
        if dashed:
            stroke.strokeDashArray = [4, 3]
        figure.add(stroke)

    def marker(x, y, i):
        if i % 2:
            figure.add(Rect(x-3, y-3, 6, 6, fillColor=white, strokeColor=colors[i], strokeWidth=1.3))
        else:
            figure.add(Circle(x, y, 3.2, fillColor=colors[i], strokeColor=None))

    data = {(r["method"], r["stage"]): 100 * r["feasible_success_rate"] for r in summary["groups"]}
    curves = {}
    for method in METHODS:
        rates = tuple(data[method, s] for s in SOURCE + TARGET)
        curves.setdefault(rates, []).append(method)
    pairs = summary["comparisons"]
    if not pairs or any(not p["all_cases_paired"] for p in pairs):
        raise ValueError("Timing estimates require matched cases and worlds.")
    n = min(p["paired_worlds"] for p in pairs)

    label(42, 502, "Learning, transfer and decision cost", size=23, bold=True)
    label(43, 481, f"Project Baby   /   {summary['protocol']}   /   {n} independently seeded worlds",
          size=11, color=gray)
    legend_x = 45
    from reportlab.pdfbase.pdfmetrics import stringWidth
    for i, methods in enumerate(curves.values()):
        name = " / ".join(METHODS[m] for m in methods)
        line(legend_x, 457, legend_x+20, 457, colors[i], 1.8, bool(i))
        marker(legend_x+10, 457, i)
        label(legend_x+27, 454, name, size=10)
        legend_x += 50 + stringWidth(name, "Helvetica", 10)

    label(43, 418, "Learning on source parcels", size=15, bold=True)
    label(430, 418, "Held-out tasks and rule change", size=15, bold=True)
    label(43, 400, "Success on feasible episodes", color=gray)
    label(430, 400, "Success on feasible episodes", color=gray)
    y0, height = 244, 139
    panels = [(77, 302), (471, 294)]
    for x0, width in panels:
        for tick in (0, 25, 50, 75, 100):
            y = y0 + tick/100*height
            line(x0, y, x0+width, y, grid, .7)
            label(x0-8, y-3, f"{tick}%", anchor="end", color=gray, size=8)
    x0, width = panels[0]
    episodes = (0, 32, 128, 384)
    for ep in episodes:
        label(x0 + width*ep/384, 228, str(ep), anchor="middle", size=8)
    label(x0+width/2, 211, "Discovery episodes", anchor="middle", color=gray)
    # ReportLab renders the continuous learning trajectories in data coordinates.
    plot = LinePlot()
    plot.x, plot.y, plot.width, plot.height = x0, y0, width, height
    plot.xValueAxis.visible = plot.yValueAxis.visible = False
    plot.xValueAxis.valueMin, plot.xValueAxis.valueMax = 0, 384
    plot.yValueAxis.valueMin, plot.yValueAxis.valueMax = 0, 100
    plot.xValueAxis.rangeRound = plot.yValueAxis.rangeRound = "none"
    plot.data = [list(zip(episodes, rates[:4])) for rates in curves]
    for i in range(len(curves)):
        plot.lines[i].strokeColor = colors[i]
        plot.lines[i].strokeWidth = 1.7
        if i:
            plot.lines[i].strokeDashArray = [4, 3]
    figure.add(plot)
    for i, rates in enumerate(curves):
        for ep, rate in zip(episodes, rates[:4]):
            marker(x0 + width*ep/384, y0 + height*rate/100, i)

    x0, width = panels[1]
    positions = [x0 + width * (.075+.29*j) for j in range(4)]
    names = ("Parcel forks", "Stream parser", "Shifted rule", "After 96 lessons")
    for x, name in zip(positions, names):
        label(x, 227, name, anchor="middle", size=8)
    mid = (positions[1]+positions[2])/2
    line(mid, y0-4, mid, y0+height+5, grid, .75, True)
    for i, rates in enumerate(curves):
        xoff = (i - (len(curves)-1)/2)*10
        xs = [v + xoff for v in positions]
        ys = [y0 + v*height/100 for v in rates[4:]]
        line(xs[2], ys[2], xs[3], ys[3], colors[i], 1.3, bool(i))
        for x, y in zip(xs, ys):
            marker(x, y, i)

    label(43, 175, "Baby decision time relative to the ordinary cache", size=15, bold=True)
    label(43, 157, "Change in time per decision", color=gray)
    label(592, 157, "Estimate [95% interval]", color=gray)
    limits = [-10, 0] + [100*v for r in pairs for v in r["interval95"]]
    span = max(10, max(limits)-min(limits))
    raw = 10**math.floor(math.log10(span/5))
    step = next(k*raw for k in (1, 2, 5, 10) if k*raw >= span/6)
    lo = step * math.floor(min(limits)/step)
    hi = step * math.ceil(max(limits)/step)
    pos = lambda v: 110 + (v-lo)/(hi-lo)*447
    for tick in range(round((hi-lo)/step)+1):
        t = lo + tick*step
        line(pos(t), 83, pos(t), 144, grid, .7)
        label(pos(t), 67, f"{t:+.0f}%" if t else "0%", size=8, anchor="middle", color=gray)
    line(pos(0), 83, pos(0), 144, gray, 1)
    line(pos(-10), 83, pos(-10), 144, colors[1], 1.2, True)
    for i, row in enumerate(pairs):
        y = 130 - 32*i
        center = row["relative_decision_time"]*100
        low, high = [v*100 for v in row["interval95"]]
        label(92, y-3, row["domain"].capitalize(), anchor="end", size=10)
        line(pos(low), y, pos(high), y, colors[0], 2.1)
        for endpoint in (low, high):
            line(pos(endpoint), y-3, pos(endpoint), y+3, colors[0], 1.3)
        figure.add(Circle(pos(center), y, 3.3, fillColor=ink, strokeColor=None))
        label(592, y-3, f"{center:+.1f}%   [{low:+.1f}, {high:+.1f}]", size=11)
    label(43, 37, "Timing intervals resample paired worlds. The dashed vertical line marks the preregistered 10% reduction.",
          color=gray, size=9)
    label(43, 21, "Methods sharing both accuracy profiles appear as one curve. The same shifted tasks are scored before and after new experience.",
          color=gray, size=9)
    target = folder / "learning.png"
    pdf = pdfium.PdfDocument(renderPDF.drawToString(figure))
    try:
        page = pdf[0]
        bitmap = page.render(scale=2)
        bitmap.to_pil().save(target)
        bitmap.close()
        page.close()
    finally:
        pdf.close()
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path(__file__).resolve().parent / "results" / "official")
    print(render(parser.parse_args().folder))

