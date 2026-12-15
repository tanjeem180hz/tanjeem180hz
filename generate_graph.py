#!/usr/bin/env python3
"""Regenerate assets/contribution-graph.svg (Cyber Neon theme) from live GitHub data."""
import re, urllib.request, datetime, pathlib
USER="tanjeem180hz"
html=urllib.request.urlopen(f"https://github.com/users/{USER}/contributions",timeout=30).read().decode()
cells=re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"',html)
if not cells: cells=[(d,l) for l,d in re.findall(r'data-level="(\d)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"',html)]
cells=sorted(set(cells))
days=[(datetime.date.fromisoformat(d),int(l)) for d,l in cells]
start=days[0][0]-datetime.timedelta(days=(days[0][0].weekday()+1)%7)
weeks=((days[-1][0]-start).days//7)+1
cell,gap,pad=15,4,26
W=pad*2+weeks*(cell+gap); H=pad*2+7*(cell+gap)
colors=["#16102e","#3b1d7a","#6d28d9","#8b5cf6","#22d3ee"]
rects=[]
for d,l in days:
    col=(d-start).days//7; row=(d.weekday()+1)%7
    x=pad+col*(cell+gap); y=pad+row*(cell+gap)
    glow=' filter="url(#glow)"' if l==4 else ''
    rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="4" fill="{colors[l]}"{glow}/>')
today=days[-1][0]; col=(today-start).days//7; row=(today.weekday()+1)%7
tx,ty=pad+col*(cell+gap)+cell/2,pad+row*(cell+gap)+cell/2
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0a0618"/><stop offset="0.55" stop-color="#12082e"/><stop offset="1" stop-color="#04121f"/></linearGradient>
<linearGradient id="border" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7c3aed"/><stop offset="0.5" stop-color="#22d3ee"/><stop offset="1" stop-color="#7c3aed"/><animate attributeName="x1" values="-1;1" dur="5s" repeatCount="indefinite"/><animate attributeName="x2" values="0;2" dur="5s" repeatCount="indefinite"/></linearGradient>
<filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset="0.5" stop-color="#ffffff" stop-opacity="0.08"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>
</defs>
<rect width="{W}" height="{H}" rx="18" fill="url(#bg)" stroke="url(#border)" stroke-width="2"/>
{''.join(rects)}
<circle cx="{tx}" cy="{ty}" r="4" fill="none" stroke="#22d3ee" stroke-width="2"><animate attributeName="r" values="4;12" dur="1.6s" repeatCount="indefinite"/><animate attributeName="opacity" values="0.9;0" dur="1.6s" repeatCount="indefinite"/></circle>
<rect x="-220" y="0" width="220" height="{H}" fill="url(#sweep)"><animate attributeName="x" values="-220;{W}" dur="5s" repeatCount="indefinite"/></rect>
</svg>'''
out=pathlib.Path(__file__).parent/"assets"/"contribution-graph.svg"
out.write_text(svg)
print(f"{len(days)} days, {weeks} weeks, latest {today}")
