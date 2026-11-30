"""captions.py <words.json> <start> <end> <out.ass> [--y 790]
Word-synced gaming captions (exact words): pages of up to 3 words, active word yellow with a small pop,
white heavy text with black stroke, centred on the caption band Y printed by layout.py.
"""
import argparse, json, re

ap = argparse.ArgumentParser()
ap.add_argument("words"); ap.add_argument("start", type=float); ap.add_argument("end", type=float); ap.add_argument("out")
ap.add_argument("--y", type=int, default=790)
a = ap.parse_args()
ws = [w for w in json.load(open(a.words)) if w[1] >= a.start - 0.05 and w[1] < a.end]

def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def clean(w):
    return re.sub(r"[^\w'$%#-]", "", w).upper()

pages, cur = [], []
for w in ws:
    if not clean(w[0]): continue
    if cur and (len(cur) == 3 or w[1] - cur[-1][2] > 0.5 or len(" ".join(clean(x[0]) for x in cur + [w])) > 18):
        pages.append(cur); cur = []
    cur.append(w)
if cur: pages.append(cur)

head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Montserrat,76,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,3,5,90,90,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
for pi, pg in enumerate(pages):
    pend = min(pg[-1][2] + 0.35, pages[pi + 1][0][1] if pi + 1 < len(pages) else a.end)
    for i, w in enumerate(pg):
        st = w[1] if i else w[1]
        en = pg[i + 1][1] if i + 1 < len(pg) else pend
        parts = []
        for j, x in enumerate(pg):
            t = clean(x[0])
            parts.append(r"{\c&H4DE1FF&\fscx108\fscy108}" + t + r"{\c&HFFFFFF&\fscx100\fscy100}" if j == i else t)
        pop = r"{\fscx80\fscy80\t(0,90,\fscx100\fscy100)}" if i == 0 else ""
        ev.append(f"Dialogue: 0,{ts(st - a.start)},{ts(en - a.start)},Cap,,0,0,0,,{{\\pos(540,{a.y})}}{pop}{' '.join(parts)}")
open(a.out, "w").write(head + "\n".join(ev) + "\n")
print(a.out, len(pages), "pages")
