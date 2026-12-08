"""Render the preselected six-timetable comparison from Phase 6 CSVs."""
import csv
import math

from reportlab.graphics import renderPDF
from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.lib.colors import HexColor, Color
import pypdfium2 as pdfium

from scenario_inputs import HERE, PRIMARY, TEST


INK = "#172c3b"
MUTED = "#455e6c"
LIGHT = "#d9e4e8"
TEAL = "#007d78"
BLUE = "#305d91"
LABELS = ["Published MBTA", "Scope A", "Original A · P95", "Original B · Historical",
          "Expanded A · P95", "Expanded B · Historical"]
WIDTH = 765


def read_table(name):
    with (HERE / "tables" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def label(d, x, y, value, size=10, color=INK, anchor="start", bold=False):
    d.add(String(x, y, str(value), fontSize=size, fontName="Helvetica-Bold" if bold else "Helvetica",
                 textAnchor=anchor, fillColor=HexColor(color)))


def rule(d, x1, y1, x2, y2, color=LIGHT, width=0.7):
    d.add(Line(x1,y1,x2,y2,strokeColor=HexColor(color),strokeWidth=width))


def sheet(height, heading, subtitle):
    d = Drawing(WIDTH, height)
    d.add(Rect(0,0,WIDTH,height,fillColor=HexColor("#ffffff"),strokeColor=None))
    label(d,25,height-32,heading,20,bold=True)
    label(d,25,height-51,subtitle,10,MUTED)
    return d


def save(d, name):
    figures = HERE / "figures"
    figures.mkdir(exist_ok=True)
    with pdfium.PdfDocument(renderPDF.drawToString(d)) as pdf:
        page = pdf[0]
        try:
            bitmap = page.render(scale=3.125)
            image = bitmap.to_pil()
            image.save(figures / (name + ".png"), dpi=(225,225))
        finally:
            page.close()


def contrast(source):
    d = sheet(345, "When arrivals run on time and when routes are delayed",
              "Mean modeled wait per transfer opportunity in minutes. Both panels use the same scale; lower is better.")
    vals = [[float(source[k][name]) for k in PRIMARY] for name in
            ("nominal_mean_wait_min", "common_expanded_P95_worst_mean_min")]
    low = math.floor(min(min(v) for v in vals))
    high = math.ceil(max(max(v) for v in vals))
    for start, end, heading, color, values in zip([190,488],[412,710],
            ["On-time arrivals", "Worst of 361 common P95 scenarios"],[TEAL,BLUE],vals):
        label(d,start,269,heading,11,bold=True)
        line_y = 70
        for tick in range(low,high+1):
            pos = start + (end-start)*(tick-low)/(high-low)
            rule(d,pos,line_y,pos,250)
            label(d,pos,line_y-15,tick,9,MUTED,anchor="middle")
        for r,value in enumerate(values):
            y = 239-r*31
            pos = start + (end-start)*(value-low)/(high-low)
            d.add(Circle(pos,y,3.8,fillColor=HexColor(color),strokeColor=HexColor("#ffffff"),strokeWidth=0.6))
            label(d,pos+7,y-3.5,f"{value:.2f}",10,color,bold=True)
        rule(d,start,line_y,end,line_y,MUTED)
    for r, txt in enumerate(LABELS):
        label(d,25,235-r*31,txt,11,bold=r in (4,5))
    rule(d,25,43,740,43)
    label(d,25,27,"Each scenario uses all 41 incoming arrivals. The P95 grid applies a 0–18 min shift to each route independently.",9,MUTED)
    label(d,25,13,"Original models used 10 complete training days; expanded models used 16 training days.",9,MUTED)
    save(d,"nominal_and_common_box")


def heldout(source, days):
    d = sheet(370, "How waiting varied across the held-out week",
              "Daily mean modeled wait in minutes across 41 opportunities. Darker cells indicate longer waits.")
    daily_values = {k:[float(days[k,day]["mean_wait_min"]) for day in TEST] for k in PRIMARY}
    low = min(min(v) for v in daily_values.values())
    high = max(max(v) for v in daily_values.values())
    w, start = 64, 168
    columns = ["Mon 26","Tue 27*","Wed 28","Thu 29","Fri 30","4 days","5 days"]
    xcoords = [start+i*w for i in range(5)] + [522,602]
    label(d, start+2,296,"October 2026",10,MUTED)
    label(d,522,296,"Pooled means",10,MUTED)
    for x, name in zip(xcoords,columns):
        label(d,x+w/2,277,name,10,anchor="middle",bold=True)
    for r,key in enumerate(PRIMARY):
        y = 248-r*29
        label(d,25,y+1,LABELS[r],10.5,bold=r in (4,5))
        for c, value in enumerate(daily_values[key]):
            frac = (value-low)/(high-low) if low != high else .5
            c0, c1 = (0.94,0.97,0.97),(0.06,0.37,0.39)
            bg = Color(*(a+(b-a)*frac for a,b in zip(c0,c1)))
            d.add(Rect(xcoords[c],y-7,w-2,26,fillColor=bg,strokeColor=None))
            label(d,xcoords[c]+w/2-1,y+1,f"{value:.2f}",11,
                  "#ffffff" if frac > .52 else INK,anchor="middle",bold=True)
        for j,n in enumerate((4,5)):
            label(d,xcoords[5+j]+w/2,y+1,f"{float(source[key][f'test{n}_mean_min']):.2f}",11,anchor="middle",bold=True)
    rule(d,503,93,503,285)
    rule(d,25,76,740,76)
    label(d,25,59,"* Tuesday contains one imputed Route 23 endpoint. The four-day mean covers Monday, Wednesday, Thursday and Friday.",9,MUTED)
    label(d,25,44,"The five-day mean covers all 205 opportunities. Each opportunity receives equal weight.",9,MUTED)
    label(d,25,29,"Wait begins three minutes after the estimated incoming arrival. The selected Route 215 timetable operates on time.",9,MUTED)
    save(d,"heldout_week")


def main():
    source = {r["timetable"]:r for r in read_table("main_comparison")}
    days = {(r["timetable"],r["scenario"]):r for r in read_table("heldout_by_day")}
    contrast(source)
    heldout(source,days)


if __name__ == "__main__":
    main()


