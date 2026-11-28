"""Render the owner figure from the audited summary and every selected intervention."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import fmean

import pypdfium2
from reportlab.graphics import renderPDF
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.lib.colors import HexColor, white


def step_for(span, target):
    rough=max(span/target,1.e-5)
    base=10**math.floor(math.log10(rough))
    return base*next(x for x in (1,2,2.5,5,10) if x>=rough/base)


def render(folder, path):
    def read(name):
        return json.loads((folder/name).read_text(encoding="utf8"))
    audit=read("audit.json")
    if audit["status"]!="passed":
        raise ValueError("Audit must pass before rendering")
    for name in ("summary","effects"):
        if sha256((folder/(name+".json")).read_bytes()).hexdigest()!=audit[name+"_sha256"]:
            raise ValueError("Evidence fingerprint mismatch")
    s,e=read("summary.json"),read("effects.json")
    pairs=[r for r in s["comparisons"] if r["control"]=="strongest"]
    samples=e["samples"]
    curve=[0.]+[fmean(sum(t["actual_net"]-t["alternative_net"] for t in row["choices"][:h])
                       for row in samples) for h in range(1,13)]
    figure=Drawing(770,480)
    ink=HexColor("#1e3642")
    muted=HexColor("#4e6570")
    light=HexColor("#dae3e4")
    accent=HexColor("#126e6b")
    amber=HexColor("#965120")
    figure.add(Rect(0,0,770,480,fillColor=white,strokeColor=None))
    def txt(x,y,value,size=11,color=ink,bold=False,anchor="start"):
        figure.add(String(x,y,value,fontName="Helvetica-Bold" if bold else "Helvetica",
                          fontSize=size,fillColor=color,textAnchor=anchor))
    def line(x1,y1,x2,y2,color,width=1,dotted=False):
        shape=Line(x1,y1,x2,y2,strokeColor=color,strokeWidth=width)
        if dotted:
            shape.strokeDashArray=[4,3]
        figure.add(shape)

    txt(32,448,"Did experience pay off?",24,bold=True)
    n=len(s["seeds"])
    txt(33,426,f"Project Baby  /  {n} paired {'world' if n==1 else 'worlds'}  /  Newborn Stage III",11,muted)
    txt(32,386,"Baby compared with the strongest alternative",16,bold=True)
    txt(33,366,"Difference in expected earnings after fees, in percentage points of the available reward",10,muted)
    all_x=[0.,1.]+[100*v for r in pairs for v in r["interval95"]]
    step=step_for(max(all_x)-min(all_x),5)
    lo,hi=math.floor(min(all_x)/step)*step,math.ceil(max(all_x)/step)*step
    xx=lambda v:160+425*(v-lo)/(hi-lo)
    for i in range(round((hi-lo)/step)+1):
        val=lo+i*step
        line(xx(val),276,xx(val),345,light,.75)
        txt(xx(val),261,f"{val:g}",9,muted,anchor="middle")
    line(xx(0),276,xx(0),345,muted,1,True)
    for y,r in zip([326,291],pairs):
        domain={"parcel":"Parcel deliveries","stream":"Date parsing"}[r["domain"]]
        txt(33,y-4,domain,11,bold=True)
        left,right=[100*v for v in r["interval95"]]
        center=100*r["effect"]
        line(xx(left),y,xx(right),y,accent,2.8)
        for edge in (left,right):
            line(xx(edge),y-4,xx(edge),y+4,accent)
        figure.add(Circle(xx(center),y,4.2,fillColor=accent,strokeColor=None))
        txt(602,y-4,f"{center:+.2f}  [{left:+.2f}, {right:+.2f}]",10)
    txt(33,238,"Bars show paired 95% intervals. Advancement required the lower end to reach +1.00 in both tasks.",10,muted)

    txt(32,196,"What happened after a paid investigation?",16,bold=True)
    txt(33,176,f"Average extra credits earned by buying versus skipping, across {len(samples)} selected investigations",10,muted)
    ystep=step_for(max(curve)-min(curve),4)
    bot,top=math.floor(min(curve)/ystep)*ystep,math.ceil(max(curve)/ystep)*ystep
    if bot==top:
        top=bot+ystep
    left,bottom,width,height=82,55,633,99
    x=lambda h:left+width*h/12
    y=lambda v:bottom+height*(v-bot)/(top-bot)
    for i in range(round((top-bot)/ystep)+1):
        v=bot+i*ystep
        line(left,y(v),left+width,y(v),light if abs(v)>1.e-9 else muted,.75)
        txt(left-9,y(v)-3,f"{v:.2f}",9,muted,anchor="end")
    plot=LinePlot()
    plot.x,plot.y,plot.width,plot.height=left,bottom,width,height
    plot.xValueAxis.visible=plot.yValueAxis.visible=False
    plot.xValueAxis.valueMin,plot.xValueAxis.valueMax=0,12
    plot.yValueAxis.valueMin,plot.yValueAxis.valueMax=bot,top
    plot.xValueAxis.rangeRound=plot.yValueAxis.rangeRound="none"
    plot.data=[list(enumerate(curve))]
    plot.lines[0].strokeColor=amber
    plot.lines[0].strokeWidth=2
    figure.add(plot)
    for h in (1,4,12):
        figure.add(Circle(x(h),y(curve[h]),3.4,fillColor=amber,strokeColor=None))
    for h in (0,1,4,8,12):
        txt(x(h),38,str(h),9,muted,anchor="middle")
    txt(399,17,"Jobs elapsed, including the job with the paid test",10,muted,anchor="middle")
    with pypdfium2.PdfDocument(renderPDF.drawToString(figure)) as pdf:
        pdf[0].render(scale=1.8).to_pil().save(path)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    render(args.folder,args.output)
