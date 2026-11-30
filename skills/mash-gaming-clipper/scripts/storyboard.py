"""storyboard.py <project> <clips.json> --cam x,y,w,h [--gx N]
clips.json: [{"n":1,"title":"...","start":S,"end":E,"frames":[t1,t2,t3,t4]}]
Builds one PNG per clip: 4 phone frames in the real stack layout (cam top 140-720, caption band 720-860 with the
exact words spoken at that moment, gameplay 860-1640), with zone labels. -> <project>/storyboard/clipN.png
"""
import argparse, json, os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

ap = argparse.ArgumentParser()
ap.add_argument("project"); ap.add_argument("clips"); ap.add_argument("--cam", required=True); ap.add_argument("--gx", type=int)
a = ap.parse_args()
P = a.project; src = os.path.join(P, "source.mp4")
words = json.load(open(os.path.join(P, "words.json")))
FONT = os.path.expanduser("~/.claude/skills/mash-clipper/assets/fonts/Montserrat.ttf")
cx, cy, cw, ch = map(int, a.cam.split(","))
os.makedirs(os.path.join(P, "storyboard"), exist_ok=True)

def frame(t):
    f = tempfile.mktemp(suffix=".png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", src, "-frames:v", "1", f], check=True)
    return Image.open(f).convert("RGB")

def cover(img, w, h):
    s = max(w / img.width, h / img.height); im = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    l, t = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((l, t, l + w, t + h))

def caption_at(t):
    cur = [w for w in words if w[1] <= t + 0.6 and w[2] >= t - 1.2]
    if not cur: return [], -1
    act = min(range(len(cur)), key=lambda i: abs(cur[i][1] - t))
    s = max(0, act - 1); page = cur[s:s + 3]
    return [w[0].strip(" ,.?!").upper() for w in page], act - s

def compose(t):
    fr = frame(t); W, H = fr.size
    gw = int(H * 1080 / 780); gx = a.gx if a.gx is not None else (W - gw) // 2
    out = cover(fr, 1080, 1920).filter(ImageFilter.GaussianBlur(40)); out = ImageEnhance.Brightness(out).enhance(0.8)
    cam = cover(fr.crop((cx, cy, cx + cw, cy + ch)), 1080, 580).filter(ImageFilter.UnsharpMask(2, 80, 2))
    out.paste(cam, (0, 140))
    out.paste(fr.crop((gx, 0, gx + gw, H)).resize((1080, 780), Image.LANCZOS), (0, 860))
    d = ImageDraw.Draw(out, "RGBA"); d.rectangle((0, 720, 1080, 860), fill=(0, 0, 0, 140))
    ws, act = caption_at(t); f = ImageFont.truetype(FONT, 70); f.set_variation_by_axes([800]) if hasattr(f, "set_variation_by_axes") else None
    txt = " ".join(ws); tw = d.textlength(txt, font=f) if ws else 0
    x = (1080 - tw) / 2
    for i, w in enumerate(ws):
        col = (255, 225, 77) if i == act else (255, 255, 255)
        d.text((x, 790), w, font=f, fill=col, anchor="lm", stroke_width=7, stroke_fill=(0, 0, 0))
        x += d.textlength(w + " ", font=f)
    return out

def label(img, txt):
    d = ImageDraw.Draw(img, "RGBA"); f = ImageFont.truetype(FONT, 34)
    d.rectangle((0, 1830, 1080, 1920), fill=(0, 0, 0, 170)); d.text((540, 1875), txt, font=f, fill="white", anchor="mm")
    return img

for c in json.load(open(a.clips)):
    tiles = [label(compose(t), f"{t - c['start']:.0f}s") for t in c["frames"]]
    pad, tw = 40, 540
    sheet = Image.new("RGB", (pad + len(tiles) * (tw + pad), 960 + 260 + pad), (18, 18, 22))
    d = ImageDraw.Draw(sheet); ft = ImageFont.truetype(FONT, 46); fs = ImageFont.truetype(FONT, 28)
    d.text((pad, 50), f"CLIP {c['n']} · {c['title']}", font=ft, fill="white")
    d.text((pad, 115), f"source {c['start']:.0f}s → {c['end']:.0f}s · {c['end'] - c['start']:.0f}s · cam top 580px · captions band 720-860 · gameplay 860-1640",
           font=fs, fill=(190, 190, 200))
    d.text((pad, 160), c.get("why", ""), font=fs, fill=(255, 225, 77))
    for i, im in enumerate(tiles):
        sheet.paste(im.resize((tw, 960), Image.LANCZOS), (pad + i * (tw + pad), 230))
    o = os.path.join(P, "storyboard", f"clip{c['n']}.png"); sheet.save(o); print(o)
