"""layout.py <in.mp4> <out.mp4> --mode stack|game|cam [--cam x,y,w,h] [--detect] [--ss S --to E]
Builds a 1080x1920 (9:16) gaming short.

stack (default when a facecam exists) - top-to-bottom:
   0-140    top safe pad (blurred game)
   140-720  FACECAM 1080x580 (cover-cropped, face centred)
   720-860  CAPTION BAND 140px (captions live here, between cam and game - never on gameplay)
   860-1640 GAMEPLAY 1080x780 (centre crop of the 16:9 game, ~1.38 crop factor keeps HUD readable)
   1640-1920 bottom safe zone (platform UI / description) - blurred game, nothing important
game  - gameplay only: blurred full-frame bg + 1080 wide game centred (y 656-1264), captions at y~1330
cam   - just-chatting / person only: full-height cover crop on the face, captions at y~1250
--detect finds the facecam rectangle (largest face's enclosing static overlay) with OpenCV and prints it.
Caption Y for each mode is printed so the caption pass uses exactly that band.
"""
import argparse, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--mode", default="stack", choices=["stack", "game", "cam"])
ap.add_argument("--cam"); ap.add_argument("--detect", action="store_true")
ap.add_argument("--gx", type=int, help="gameplay crop left edge (keep facecam out of the game crop)")
ap.add_argument("--ass", help="burn this .ass caption file in the same pass")
ap.add_argument("--ss"); ap.add_argument("--to")
a = ap.parse_args()

def probe(k):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", f"stream={k}",
                           "-of", "csv=p=0", a.inp], capture_output=True, text=True).stdout.strip()
W, H = int(probe("width")), int(probe("height"))

def detect_cam():
    import cv2
    cap = cv2.VideoCapture(a.inp); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 300
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    boxes = []
    for i in range(12):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * (i + 0.5) / 12)); ok, f = cap.read()
        if not ok: continue
        fs = casc.detectMultiScale(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(W // 30, W // 30))
        if len(fs): boxes.append(max(fs, key=lambda b: b[2] * b[3]))
    if len(boxes) < 4: return None
    xs = sorted(b[0] + b[2] / 2 for b in boxes); ys = sorted(b[1] + b[3] / 2 for b in boxes)
    sz = sorted(b[2] for b in boxes)[len(boxes) // 2]
    cx, cy = xs[len(xs) // 2], ys[len(ys) // 2]
    if sz > H * 0.35: return "FULL"  # face fills the frame -> person-only video
    w, h = int(sz * 3.4), int(sz * 3.4 * 580 / 1080)
    x = int(min(max(cx - w / 2, 0), W - w)); y = int(min(max(cy - h * 0.45, 0), H - h))
    return f"{x},{y},{w},{h}"

if a.detect:
    print("CAM", detect_cam() or "NONE"); sys.exit()

blur = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:4,eq=brightness=-0.12"
if a.mode == "stack":
    x, y, w, h = map(int, (a.cam or detect_cam() or "").split(","))
    gw = int(H * 1080 / 780)  # game crop width for 1080x780 at native height
    gx = a.gx if a.gx is not None else (W - gw) // 2
    gx = max(0, min(gx, W - gw))
    fc = (f"[0:v]split=3[b][c][g];[b]{blur}[bg];"
          f"[c]crop={w}:{h}:{x}:{y},scale=1080:580:force_original_aspect_ratio=increase,crop=1080:580,unsharp=5:5:1.0:5:5:0.0[cam];"
          f"[g]crop={gw}:{H}:{gx}:0,scale=1080:780[gm];"
          f"[bg][cam]overlay=0:140[t];[t]drawbox=0:720:1080:140:black@0.55:fill[t2];[t2][gm]overlay=0:860,format=yuv420p[v]")
    cap_y = 790
elif a.mode == "game":
    fc = f"[0:v]split=2[b][g];[b]{blur}[bg];[g]scale=1080:-2[gm];[bg][gm]overlay=0:(H-h)/2,format=yuv420p[v]"
    cap_y = 1330
else:
    fc = "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p[v]"
    cap_y = 1250
if a.ass:
    import os
    fd = os.path.expanduser("~/.claude/skills/mash-clipper/assets/fonts")
    fc = fc.replace("[v]", "[pre]") + f";[pre]ass={a.ass}:fontsdir={fd}[v]"
cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error"] + (["-ss", a.ss] if a.ss else []) + (["-to", a.to] if a.to else []) + \
      ["-i", a.inp, "-filter_complex", fc, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-crf", "17",
       "-preset", "slow", "-r", "60", "-c:a", "aac", "-b:a", "192k", a.out]
subprocess.run(cmd, check=True)
print(f"OK {a.out}  CAPTION_CENTER_Y={cap_y}")
