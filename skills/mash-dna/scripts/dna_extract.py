#!/usr/bin/env python3
"""dna_extract.py - pull the DNA (edit style) out of any reference reel, edit or graphic.

    python3 dna_extract.py <video-or-image-or-url> --out <project>/dna

Needs only ffmpeg + numpy + opencv (+ yt-dlp for links). Writes into --out:
    source.<ext>        the input (links downloaded with yt-dlp, for style analysis only)
    sheet_1fps.jpg      one frame per second, tiled (LOOK at it)
    sheet_shots.jpg     the middle frame of every shot, numbered (LOOK at it)
    dna.json            measured DNA: format, cuts, shot lengths, pace, per-shot camera move,
                        flashes, palette, brightness/contrast, audio energy hits + tempo guess
The skill then reads the sheets with its own eyes and writes DNA.md + recipe.json.
"""
import argparse, json, os, shutil, subprocess, sys
import numpy as np, cv2

IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def fetch(src, out):
    if os.path.exists(src):
        ext = os.path.splitext(src)[1].lower() or ".mp4"
        dst = os.path.join(out, "source" + ext)
        if os.path.abspath(src) != os.path.abspath(dst):
            shutil.copy(src, dst)
        return dst
    if not shutil.which("yt-dlp"):
        sys.exit("Link given but yt-dlp is not installed. Download the reel yourself and pass the file path.")
    dst = os.path.join(out, "source.mp4")
    r = sh(["yt-dlp", "-f", "bv*[height<=1080]+ba/b", "--merge-output-format", "mp4", "-o", dst, src])
    if r.returncode or not os.path.exists(dst):
        sys.exit("yt-dlp failed:\n" + r.stderr[-800:])
    return dst


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(x) for x in c)


def palette(frames, k=6):
    px = np.concatenate([cv2.resize(f, (64, 64)).reshape(-1, 3) for f in frames]).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, lab, cen = cv2.kmeans(px, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(lab.ravel(), minlength=k) / len(lab)
    order = np.argsort(-share)
    return [{"hex": hexc(cen[i][::-1]), "share": round(float(share[i]), 3)} for i in order]


def look(frames):
    g = np.stack([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames]).astype(np.float32)
    hsv = np.stack([cv2.cvtColor(f, cv2.COLOR_BGR2HSV) for f in frames])
    return {"brightness": round(float(g.mean() / 255), 3), "contrast": round(float(g.std() / 128), 3),
            "dark_ratio": round(float((g < 40).mean()), 3), "saturation": round(float(hsv[..., 1].mean() / 255), 3)}


def tile(frames, path, labels=None, cols=6, w=240):
    if not frames:
        return
    h = int(w * frames[0].shape[0] / frames[0].shape[1])
    cells = []
    for i, f in enumerate(frames):
        c = cv2.resize(f, (w, h))
        if labels:
            cv2.rectangle(c, (0, 0), (w, 22), (0, 0, 0), -1)
            cv2.putText(c, labels[i], (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        cells.append(c)
    while len(cells) % cols:
        cells.append(np.zeros_like(cells[0]))
    rows = [np.hstack(cells[i:i + cols]) for i in range(0, len(cells), cols)]
    cv2.imwrite(path, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])


def camera_move(a, b):
    """Classify motion between two small grey frames: zoom-in/out, pan, shake, static."""
    flow = cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    h, w = a.shape
    ys, xs = np.mgrid[0:h, 0:w]
    rx, ry = xs - w / 2, ys - h / 2
    norm = np.sqrt(rx ** 2 + ry ** 2) + 1e-6
    radial = float(((flow[..., 0] * rx + flow[..., 1] * ry) / norm).mean())
    mx, my = float(flow[..., 0].mean()), float(flow[..., 1].mean())
    mag = float(np.linalg.norm(flow, axis=2).mean())
    return radial, mx, my, mag


def analyse_video(path, out):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    step = max(1, round(fps / 10))  # sample ~10 fps
    hists, greys, bright, keep, times = [], [], [], [], []
    i = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if i % step == 0:
            small = cv2.resize(f, (160, int(160 * H / W)))
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
            hh = cv2.calcHist([hsv], [0, 1], None, [16, 8], [0, 180, 0, 256])
            hists.append(cv2.normalize(hh, None).flatten())
            g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            greys.append(g); bright.append(float(g.mean()))
            keep.append(f); times.append(i / fps)
        i += 1
    cap.release()
    dur = n / fps if n else (times[-1] if times else 0)
    if not keep:
        sys.exit("Could not read any frames.")

    # cuts: histogram jump well above the clip's normal frame-to-frame change
    d = np.array([0] + [cv2.compareHist(hists[j - 1], hists[j], cv2.HISTCMP_BHATTACHARYYA) for j in range(1, len(hists))])
    thr = max(0.28, float(np.median(d) + 4 * np.std(d)))
    cuts = [0.0]
    for j in np.where(d > thr)[0]:
        if times[j] - cuts[-1] >= 0.25:
            cuts.append(round(times[j], 2))
    bounds = cuts + [round(dur, 2)]

    # flashes: brightness spike up and back within 0.3 s
    b = np.array(bright)
    flashes = [round(times[j], 2) for j in range(1, len(b) - 1)
               if b[j] - min(b[j - 1], b[j + 1]) > 45 and b[j] > 150]

    shots, mids = [], []
    for s, (a0, a1) in enumerate(zip(bounds[:-1], bounds[1:])):
        idx = [j for j, t in enumerate(times) if a0 <= t < a1]
        if not idx:
            continue
        rad, mag, pan = [], [], []
        for j in idx[1:]:
            r, mx, my, m = camera_move(greys[j - 1], greys[j])
            rad.append(r); mag.append(m); pan.append((mx, my))
        r = float(np.mean(rad)) if rad else 0; m = float(np.mean(mag)) if mag else 0
        jitter = float(np.std([p[0] for p in pan] + [p[1] for p in pan])) if pan else 0
        px = float(np.mean([p[0] for p in pan])) if pan else 0
        py = float(np.mean([p[1] for p in pan])) if pan else 0
        if m < 0.15: move = "static"
        elif jitter > 1.2 and abs(r) < 0.3: move = "shake"
        elif r > 0.12: move = "zoom-in"
        elif r < -0.12: move = "zoom-out"
        elif abs(px) > abs(py) and abs(px) > 0.2: move = "pan-left" if px > 0 else "pan-right"
        elif abs(py) > 0.2: move = "tilt-up" if py > 0 else "tilt-down"
        else: move = "subtle-drift"
        mid = keep[idx[len(idx) // 2]]
        mids.append(mid)
        lk = look([keep[k] for k in idx[::max(1, len(idx) // 3)]])
        shots.append({"n": s + 1, "start": a0, "end": a1, "len": round(a1 - a0, 2), "move": move,
                      "speed": "fast" if m > 2.5 else "medium" if m > 0.8 else "slow", **lk})

    lens = [x["len"] for x in shots]
    per_s = [keep[j] for j, t in enumerate(times) if abs(t - round(t)) < 0.051][:60]
    tile(per_s, os.path.join(out, "sheet_1fps.jpg"), [f"{round(times[j])}s" for j, t in enumerate(times) if abs(t - round(t)) < 0.051][:60])
    tile(mids, os.path.join(out, "sheet_shots.jpg"), [f"#{x['n']} {x['start']}s {x['move']}" for x in shots])

    return {
        "kind": "video", "width": W, "height": H, "aspect": aspect(W, H), "fps": round(fps, 2), "duration": round(dur, 2),
        "shots_count": len(shots), "avg_shot": round(float(np.mean(lens)), 2) if lens else None,
        "median_shot": round(float(np.median(lens)), 2) if lens else None,
        "cuts_per_10s": round(10 * len(shots) / dur, 1) if dur else None,
        "camera_moves": {m: sum(1 for x in shots if x["move"] == m) for m in sorted({x["move"] for x in shots})},
        "flashes": flashes, "palette": palette(keep[::max(1, len(keep) // 30)]), "look": look(keep[::max(1, len(keep) // 30)]),
        "shots": shots, "audio": audio(path, dur, cuts),
    }


def audio(path, dur, cuts):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True)
    if r.returncode or not r.stdout:
        return {"has_audio": False}
    x = np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768
    hop = 80  # 10 ms
    env = np.sqrt(np.convolve(x ** 2, np.ones(hop) / hop, "same")[::hop])
    if env.max() < 1e-3:
        return {"has_audio": True, "silent": True}
    flux = np.maximum(0, np.diff(env, prepend=env[0]))
    thr = flux.mean() + 3 * flux.std()
    hits, last = [], -1
    for i in np.where(flux > thr)[0]:
        if i - last > 15:
            hits.append(round(i / 100, 2)); last = i
    bpm = None
    f = flux - flux.mean()
    ac = np.correlate(f, f, "full")[len(f) - 1:]
    lo, hi = int(100 * 60 / 180), int(100 * 60 / 70)
    if len(ac) > hi:
        lag = lo + int(np.argmax(ac[lo:hi]))
        bpm = round(6000 / lag, 1)
    on_beat = sum(1 for c in cuts[1:] if any(abs(c - h) < 0.08 for h in hits))
    return {"has_audio": True, "tempo_guess_bpm": bpm, "hits": hits[:200],
            "cuts_on_hits": f"{on_beat}/{max(0, len(cuts) - 1)}",
            "loudest_moments": [round(float(t) / 100, 2) for t in np.argsort(-env)[:400:40]]}


def aspect(w, h):
    r = w / h
    for name, v in [("9:16", 9 / 16), ("4:5", 0.8), ("1:1", 1), ("16:9", 16 / 9)]:
        if abs(r - v) < 0.04:
            return name
    return f"{w}x{h}"


def analyse_image(path, out):
    f = cv2.imread(path)
    H, W = f.shape[:2]
    cv2.imwrite(os.path.join(out, "sheet_shots.jpg"), f)
    return {"kind": "image", "width": W, "height": H, "aspect": aspect(W, H), "palette": palette([f], 8), "look": look([f])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    src = fetch(a.src, a.out)
    rep = analyse_image(src, a.out) if os.path.splitext(src)[1].lower() in IMG_EXT else analyse_video(src, a.out)
    rep["source"] = os.path.basename(src)
    json.dump(rep, open(os.path.join(a.out, "dna.json"), "w"), indent=1)
    s = {k: rep.get(k) for k in ("kind", "aspect", "duration", "shots_count", "avg_shot", "cuts_per_10s", "camera_moves", "flashes")}
    s["palette"] = [p["hex"] for p in rep["palette"]]
    if rep.get("audio"):
        s["tempo"] = rep["audio"].get("tempo_guess_bpm"); s["cuts_on_hits"] = rep["audio"].get("cuts_on_hits")
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main()
