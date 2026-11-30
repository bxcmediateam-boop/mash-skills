# Recipe: AR hand-gesture UI reel (Vision-Pro style)

Proven on a real reel: an SD card picked up from a desk with a "Reading SD card" loader to 100%, a tap opens a Finder window, a tap opens a folder, a swipe brings out a 3D carousel of your own clips, swipes rotate it 1:1 with the finger, a tap selects a clip. Graphics sit BEHIND the hands. Use this whenever a reference shows hands tapping, swiping or holding floating UI.

## Shoot rules (tell the user before they film)
- Phone locked or handheld steady, 4K 30 fps, plain dark wall, hands well lit.
- Each gesture should be clear: tap = a short jab and a stop, swipe = a fast sideways sweep. Pause 1 s between gestures.

## Pipeline (run in the project folder; models: `hand_landmarker.task`, `selfie_multiclass_256x256.tflite` from MediaPipe)
1. `ffmpeg -i raw.MOV -vf scale=540:960,fps=30 track_src.mp4` (small proxy for tracking)
2. `python3 scripts/matte.py`: a skeleton hand mask (mask.avi)
3. `python3 scripts/seg3.py`: skin segmentation gated by the skeleton, giving a soft hand matte (mask3.avi)
4. `python3 scripts/tips.py`: fingertips for both hands + a per-frame camera affine from background optical flow (hands masked out), saved to tips.json
5. `python3 scripts/gestures.py tips.json`: the real TAP and SWIPE timestamps. **Eye-check each one on its frame.**
6. If an object is held (card, phone), template-track it and smooth it with `scripts/smooth.py` (median 7 + gaussian), giving anchors.json
7. Chain the camera affines into world matrices per UI layer (desk layer, wall layer), smooth them, and save world.json
8. Hand layer: `ffmpeg` with `template/two_layer_grade_4k.txt` gives the graded plate + `hands.webm` (VP9 alpha), which sits ABOVE the UI
9. Generator: copy `template/gen_example.py` and set TAP/SWIPE times, the panel media and the text. It writes the HyperFrames index.html with every value baked per frame at 60 fps (deterministic `tl.set`).
10. Render: `npx hyperframes render --resolution portrait-4k -q delivery --fps 60`, then `ffmpeg -vf tmix=frames=2,fps=30` for motion blur, then x264 CRF 14 `-g 30 -keyint_min 30 -sc_threshold 0 -x264-params open-gop=0`

## Hard rules (each one cost a revision once; never repeat)
1. A graphic fires ONLY on the real gesture frame. Nothing appears before the hand does it.
2. Anchor to the object the user actually touches. Convert the screen fingertip to layer coordinates (`to_ref`) so a tap lands ON the graphic it opens. If there are two objects (two SD cards), label the picked one, put a small secondary label on the other, and exit both before the lift.
3. Carousel: angle = fingertip x, 1:1, monotonic (no snap-back), all swipes rotate in the direction the finger moves, then a spring glide to the next slot that never reverses. Pre-timed eased swipes feel laggy.
4. Panels enter solid (opacity ramps 3x faster than position) and are never ghosted.
5. Tap on a panel selects it: it grows to the centre and the others fade. The talking/hero clip is placed in the slot under the tap.
6. Grade: two layers merged by the hand matte. The background goes dark and cinematic, and the hands stay natural (higher saturation, lifted mids). A single LUT makes skin blotchy.
7. The HUD (clock/date/status): the date appears ONCE, the clock digits are tight (no tabular-nums), the icons are evenly spaced, and there is a clean gap above the carousel.
8. Lock UI layers to the camera motion (background flow), not to a smoothed object track.
9. No SFX unless asked. Music bed at -18 dB peak with fades.
10. Render 60 fps and blend to 30 for real motion blur, 4K only for the final.
