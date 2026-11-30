"""find_highlights.py <project> [--max 10]
Reads <project>/words.json ([word,start,end]) + source.mp4, adds measured audio spikes,
runs the vendored ColinGPT9 detector (MIT) and writes <project>/highlights.json + highlights.txt.
Works for any game: action cues (chase/crash/stunt/combat/reaction/milestone) are game-agnostic words
("bro he's chasing me", "no way", "clutch", "let's go"). Claude still re-reads lines.txt and adds its own picks.
"""
import argparse, json, os, re, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "engine"))
from gta_highlights import Config, Evidence, detect  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("project"); ap.add_argument("--max", type=int, default=10)
a = ap.parse_args()
p = a.project
words = json.load(open(os.path.join(p, "words.json")))

# words -> utterances (split on pause >0.6s or sentence end)
utts, cur = [], []
for w in words:
    if cur and (w[1] - cur[-1][2] > 0.6 or re.search(r"[.!?]$", cur[-1][0])):
        utts.append(cur); cur = []
    cur.append(w)
if cur: utts.append(cur)
ev = [Evidence(u[0][1], max(u[-1][2], u[0][1] + 0.1), "transcript", 1.0, " ".join(x[0] for x in u)) for u in utts]

src = os.path.join(p, "source.mp4")
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                           capture_output=True, text=True).stdout.strip() or words[-1][2])
# audio spikes: 1s RMS windows >= 6 dB over the 30s median (screams, explosions, gunfire)
try:
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-af",
                          "asetnsamples=48000,astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    lv = [float(x) if x not in ("-inf", "inf") else -90 for x in re.findall(r"RMS_level=(\S+)", out)]
    for i, v in enumerate(lv):
        win = sorted(lv[max(0, i - 15):i + 15]); med = win[len(win) // 2]
        if v - med >= 6:
            ev.append(Evidence(float(i), float(i + 1), "audio_spike", min(1.0, (v - med) / 15), verified=True))
except Exception as e:  # noqa: BLE001
    print("audio scan skipped:", e)

hl = detect(ev, dur, Config(max_highlights=a.max, roleplay_enabled=True))
rows = [dict(start=round(h.start, 2), end=round(h.end, 2), peak=round(h.peak, 2), category=h.category,
             score=round(h.score, 3), title=h.title, reason=h.reason) for h in hl]
json.dump(rows, open(os.path.join(p, "highlights.json"), "w"), indent=1)
with open(os.path.join(p, "highlights.txt"), "w") as f:
    for r in rows:
        f.write(f"{r['start']:>8.1f}-{r['end']:<8.1f} {r['category']:<14} {r['score']:.2f}  {r['title']}\n")
print(open(os.path.join(p, "highlights.txt")).read() or "No rule-based highlights; pick from lines.txt.")
