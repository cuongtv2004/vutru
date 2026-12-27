#!/usr/bin/env python3
"""
Sinh assets/sky-data.js cho chế độ "Bầu trời đêm": sao thật (cấp sao <= 4.5) và đường nối 16 chòm sao.
Nguồn: d3-celestial (c) 2015 Olaf Frohn, giấy phép BSD-3 — https://github.com/ofrohn/d3-celestial

    python tools/gen-sky.py                          # cần mạng
    python tools/gen-sky.py stars.6.json lines.json  # dùng file đã tải sẵn
"""
import json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://cdn.jsdelivr.net/gh/ofrohn/d3-celestial@master/data/"
WANT = "Ari Tau Gem Cnc Leo Vir Lib Sco Sgr Cap Aqr Psc Ori UMa Cas Cyg".split()
# Gấu Lớn chỉ lấy 7 sao Bắc Đẩu cho dễ nhận ra (độ: xích kinh, xích vĩ)
DIPPER = [[206.9, 49.3], [201.0, 54.9], [193.5, 56.0], [183.9, 57.0], [165.9, 61.8], [165.5, 56.4], [178.5, 53.7], [183.9, 57.0]]


def load(i, name):
    if len(sys.argv) > 2:
        return json.load(open(sys.argv[i], encoding="utf-8"))["features"]
    return json.load(urllib.request.urlopen(BASE + name, timeout=60))["features"]


ra = lambda x: round(x % 360, 2)
stars = []
for f in load(1, "stars.6.json"):
    mag = float(f["properties"]["mag"])
    if mag <= 4.5:
        x, y = f["geometry"]["coordinates"]
        stars.append([ra(x), round(y, 2), round(mag, 1), round(float(f["properties"]["bv"] or 0), 1)])
stars.sort(key=lambda s: s[2])
figs = {f["id"]: [[[ra(x), round(y, 2)] for x, y in line] for line in f["geometry"]["coordinates"]]
        for f in load(2, "constellations.lines.json") if f["id"] in WANT}
figs["UMa"] = [DIPPER]
assert set(figs) == set(WANT), set(WANT) - set(figs)

js = lambda v: json.dumps(v, separators=(",", ":"))
out = os.path.join(ROOT, "assets", "sky-data.js")
with open(out, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("// Sinh bằng tools/gen-sky.py từ d3-celestial (c) 2015 Olaf Frohn, giấy phép BSD-3.\n"
             "// SKY_STARS: [xích kinh, xích vĩ (độ), cấp sao, chỉ số màu B-V]; SKY_FIGS: các nét nối của từng chòm sao.\n")
    fh.write("const SKY_STARS=" + js(stars) + ";\n")
    fh.write("const SKY_FIGS=" + js({k: figs[k] for k in WANT}) + ";\n")
print(out, os.path.getsize(out), "bytes;", len(stars), "stars;", len(figs), "figures")
