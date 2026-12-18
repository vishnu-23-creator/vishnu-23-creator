"""Render a profile banner from GitHub's contribution calendar."""
import datetime as dt
import calendar
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape
import math

ROOT = Path(__file__).resolve().parents[1]
USER = "vishnu-23-creator"

def fetch():
    end = dt.datetime.now(dt.timezone.utc)
    start = (end - dt.timedelta(days=364)).replace(hour=0, minute=0, second=0, microsecond=0)
    query = """query($login:String!,$from:DateTime!,$to:DateTime!){
      user(login:$login){contributionsCollection(from:$from,to:$to){
        contributionCalendar{weeks{contributionDays{date contributionCount}}}
      }}
    }"""
    payload = json.dumps({"query":query,"variables":{"login":USER,"from":start.isoformat(),"to":end.isoformat()}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=payload,
        headers={"Authorization":"Bearer " + os.environ["GITHUB_TOKEN"],
                 "Content-Type":"application/json","User-Agent":"profile-art-renderer"})
    with urllib.request.urlopen(req, timeout=45) as response:
        result=json.load(response)
    if result.get("errors") or not result.get("data",{}).get("user"):
        raise RuntimeError(str(result.get("errors","User not found")))
    weeks=result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return sorted((d["date"],d["contributionCount"]) for w in weeks for d in w["contributionDays"]
                  if start.date().isoformat() <= d["date"] <= end.date().isoformat())

def render(days, phase=0):
    days=sorted(days)[-365:]
    total=sum(n for _,n in days)
    end=days[-1][0] if days else "awaiting sync"
    s=['''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="555" viewBox="0 0 1000 555">
<defs>
<linearGradient id="bg" x2="1" y2="1"><stop stop-color="#231b9e"/><stop offset=".52" stop-color="#3324f5"/><stop offset="1" stop-color="#2115c7"/></linearGradient>
<pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".55" fill="#c1caff" opacity=".23"/></pattern>
<clipPath id="name"><text x="57" y="331" font-family="monospace" font-size="135" font-weight="bold" textLength="650" lengthAdjust="spacingAndGlyphs">VISHNU</text></clipPath>
<clipPath id="p1"><rect x="20" y="20" width="312" height="174"/></clipPath>
<clipPath id="p2"><rect x="344" y="20" width="312" height="174"/></clipPath>
<clipPath id="p3"><rect x="668" y="20" width="312" height="174"/></clipPath>
</defs><rect width="1000" height="555" fill="url(#bg)"/><rect width="1000" height="555" fill="url(#grain)"/>''']
    def text(x,y,value,size,fill="#e6ecff",weight="normal",extra=""):
        s.append(f'<text x="{x}" y="{y}" fill="{fill}" font-family="Courier New, Courier, monospace" font-size="{size}" font-weight="{weight}" {extra}>{escape(str(value))}</text>')
    # Three original dot-screen studies of a wave, a torus and a topographic surface.
    for panel in range(3):
        left=20+324*panel
        s.append(f'<g clip-path="url(#p{panel+1})"><rect x="{left}" y="20" width="312" height="174" fill="#0b1030"/>')
        dots=[[] for _ in range(7)]
        for j in range(57):
            for i in range(104):
                u=i/103; v=j/56
                if panel==0:
                    z=math.sin(u*9+v*4+phase)*.32+math.cos(u*5-v*7-phase)*.16
                    x=left+156+(u-.5)*390*(.65+v*.48)
                    y=102+(v-.5)*106-z*49
                    light=(math.cos(u*9+v*4+phase)+1)/2*.72+.16
                elif panel==1:
                    a=u*2*math.pi+phase; b=v*2*math.pi
                    radius=1.65+.62*math.cos(b)
                    xx=radius*math.cos(a); yy=radius*math.sin(a)
                    zz=.62*math.sin(b)
                    x=left+156+xx*52
                    y=105+(yy*.47-zz*.88)*39
                    light=max(.12,.52+.34*math.sin(b)+.13*math.cos(a))
                else:
                    x=left+156+(u-v)*148
                    z=math.sin(u*7+phase)*math.cos(v*6-phase)
                    y=83+(u+v-1)*48-z*34
                    light=max(.12,min(.95,.52+z*.35))
                if left+3<x<left+309 and 23<y<191:
                    k=min(6,int(light*7))
                    r=.6+light*.76
                    dots[k].append(f'M{x:.1f} {y:.1f}h{r*1.8:.2f}v{r*1.8:.2f}h-{r*1.8:.2f}z')
        for color,paths in zip(["#26366c","#384b91","#5062ae","#7284c9","#97a8e6","#c1ceff","#eef3ff"],dots):
            s.append(f'<path fill="{color}" d="{"".join(paths)}"/>')
        text(left+9,36,f"0{panel+1} / FIELD STUDY",9,"#a7b7ef")
        s.append('</g>')
    s.append('<path d="M20 209H980" stroke="#b0b9ff" stroke-opacity=".6"/><rect x="20" y="220" width="960" height="146" rx="7" fill="#0d1431" stroke="#8795ff" stroke-opacity=".6"/>')
    text(33,238,"vishnu@github  ~  /identity",11,"#92a7ff")
    # Build each letter from actual code characters. Explicit placement also
    # renders consistently in SVG viewers that do not support text clipping.
    s.append("<g>")
    glyphs={
        "V":["10001","10001","10001","10001","10001","01010","00100"],
        "I":["11111","00100","00100","00100","00100","00100","11111"],
        "S":["01111","10000","10000","01110","00001","00001","11110"],
        "H":["10001","10001","10001","11111","10001","10001","10001"],
        "N":["10001","11001","11001","10101","10011","10011","10001"],
        "U":["10001","10001","10001","10001","10001","10001","01110"]}
    chars="01abcdef{}[]<>/;="
    for letter_index,letter in enumerate("VISHNU"):
        for row in range(14):
            for col in range(15):
                if glyphs[letter][row//2][col//3]=="1":
                    offset=(row*13+col*7+letter_index*5)%len(chars)
                    tick=int((phase/(2*math.pi)*len(chars)) + 1e-8)
                    char=chars[(offset+tick)%len(chars)]
                    x=43+letter_index*113+col*6.2
                    y=253+row*7
                    text(x,y,char,9,
                         ["#62f5a9","#88ffc3","#3bda91"][(row+col)%3],"bold")
    s.append('</g><path d="M729 232V354" stroke="#7181ed" stroke-opacity=".5"/>')
    text(751,259,"PROFILE",11,"#94a8ff","bold")
    text(751,284,"CS student",17,"#eff3ff","bold")
    text(751,307,"Python / C",13,"#c8d4ff")
    text(751,328,"HTML / CSS",13,"#c8d4ff")
    # A white terminal caret blinks beside each profile label.
    if int(phase / (2*math.pi) * 16) % 8 < 4:
        for x,y,h in [(839,317,13)]:
            s.append(f'<rect x="{x}" y="{y}" width="2" height="{h}" fill="#ffffff"/>')
    s.append('<path d="M20 381H980" stroke="#b0b9ff" stroke-opacity=".6"/>')
    text(20,413,f"{total:,}",28,"#f2f5ff","bold")
    text(20 + len(f"{total:,}") * 28 * .6 + 15,411,"CONTRIBUTIONS",15,"#d2dcff","bold")
    text(819,411,"LAST 12 MONTHS",13,"#d2dcff","bold")
    maximum=max((n for _,n in days),default=1) or 1
    for i,(_,n) in enumerate(days):
        x=21+i*958/max(1,len(days)-1)
        height=72*n/maximum
        for k in range(math.ceil(height/3)):
            y=508-k*3
            s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="1.65" height="1.65" fill="#d8e2ff"/>')
        if not n:
            s.append(f'<rect x="{x:.1f}" y="508" width="1.65" height="1.65" fill="#7887ef"/>')
    # Center each label over its rolling monthly interval. The final
    # interval ends at the right edge, so November never leaves a blank tail.
    if days:
        first=dt.date.fromisoformat(days[0][0])
        end_exclusive=dt.date.fromisoformat(days[-1][0])+dt.timedelta(days=1)
        span=(end_exclusive-first).days
        def month_offset(date, offset):
            absolute=date.year*12+date.month-1+offset
            year,month=divmod(absolute,12)
            month+=1
            return dt.date(year,month,min(date.day,calendar.monthrange(year,month)[1]))
        for month in range(12):
            left=month_offset(first,month)
            right=month_offset(first,month+1) if month<11 else end_exclusive
            midpoint=((left-first).days+(right-first).days)/2
            x=21+958*midpoint/max(1,span)
            text(x,532,left.strftime("%b"),11,"#c4d0ff","bold",'text-anchor="middle"')
    text(20,548,"",9)
    s.append('</svg>')
    (ROOT/"assets").mkdir(exist_ok=True)
    return "".join(s)

def export_gif(days):
    import io
    import resvg_py
    from PIL import Image
    folder=ROOT/"assets"
    folder.mkdir(exist_ok=True)
    frames=[]
    palette=None
    for frame in range(16):
        svg=render(days, 2*math.pi*frame/16)
        if frame==0:
            (folder/"profile.svg").write_text(svg)
        png=resvg_py.svg_to_bytes(svg_string=svg)
        image=Image.open(io.BytesIO(png)).convert("RGB")
        if palette is None:
            indexed=image.quantize(colors=256)
            palette=indexed
        else:
            indexed=image.quantize(palette=palette, dither=Image.Dither.NONE)
        frames.append(indexed)
    frames[0].save(folder/"profile.gif", save_all=True, append_images=frames[1:],
                   duration=140, loop=0, optimize=False, disposal=1)
    print(f"Rendered {len(frames)} frames from {len(days)} days")

if __name__ == "__main__":
    if len(sys.argv)>1:
        days=json.loads(Path(sys.argv[1]).read_text())
    else:
        days=fetch()
    export_gif(days)
