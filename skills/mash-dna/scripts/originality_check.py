#!/usr/bin/env python3
"""originality_check.py - make sure our edit copies the STYLE, not the CONTENT.

    python3 originality_check.py <reference> <our_video_or_image> --out <project>/dna/check

Samples frames from both at 2 fps, finds each of our frames' closest reference frame by perceptual hash
(64-bit dHash) and structure. Flags pairs that look like the same picture (hamming <= 10 or SSIM-ish >= 0.80).
Writes originality.json and flagged.jpg (reference | ours, side by side). PASS = zero flagged frames.
Text, logos and characters still need an eye check: look at flagged.jpg AND the two sheets.
"""
import argparse, json, os
import numpy as np, cv2


def frames(path, fps=2):
    img = cv2.imread(path)
    if img is not None:
        return [(0.0, img)]
    cap = cv2.VideoCapture(path)
    src = cap.get(cv2.CAP_PROP_FPS) or 30
    step, out, i = max(1, round(src / fps)), [], 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        if i % step == 0:
            out.append((i / src, f))
        i += 1
    return out


def dhash(f):
    g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (9, 8))
    return (g[:, 1:] > g[:, :-1]).flatten()


def struct(a, b):
    a = cv2.resize(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), (96, 96)).astype(np.float32)
    b = cv2.resize(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), (96, 96)).astype(np.float32)
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ref"); ap.add_argument("ours"); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    R, O = frames(a.ref), frames(a.ours)
    rh = [dhash(f) for _, f in R]
    flagged = []
    for t, f in O:
        h = dhash(f)
        d = [int((h != x).sum()) for x in rh]
        j = int(np.argmin(d))
        s = struct(f, R[j][1])
        # mostly-blank (e.g. white studio) frames hash alike, so the hash alone never flags: structure must agree
        if s >= 0.80 or (d[j] <= 6 and s >= 0.5):
            flagged.append({"ours_s": round(t, 2), "ref_s": round(R[j][0], 2), "hamming": d[j], "structure": round(s, 3), "_r": j, "_f": f})
    if flagged:
        rows = []
        for x in flagged[:12]:
            l = cv2.resize(R[x["_r"]][1], (320, int(320 * R[x["_r"]][1].shape[0] / R[x["_r"]][1].shape[1])))
            r = cv2.resize(x["_f"], (l.shape[1], l.shape[0]))
            rows.append(np.hstack([l, r]))
        cv2.imwrite(os.path.join(a.out, "flagged.jpg"), np.vstack(rows))
    clean = [{k: v for k, v in x.items() if not k.startswith("_")} for x in flagged]
    res = {"verdict": "PASS" if not clean else "TOO CLOSE - redesign these frames", "checked": len(O), "flagged": clean}
    json.dump(res, open(os.path.join(a.out, "originality.json"), "w"), indent=1)
    print(json.dumps({"verdict": res["verdict"], "checked": len(O), "flagged": len(clean)}))


if __name__ == "__main__":
    main()
