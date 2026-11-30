#!/usr/bin/env python3
"""v2: gesture-driven AR UI. World-locked to camera motion, carousel driven 1:1 by the real fingertip,
events on real tap frames. Values baked at 60 fps (renders at 60 -> frame-blended to 30 for motion blur)."""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
W = json.load(open(os.path.join(HERE, "world.json")))
FREE = {i: t for i, t in json.load(open(os.path.join(HERE, "free.json")))}
FPS, DUR, BAKE = 30, 17.6, 60
NF = int(DUR*FPS)

def clamp(v, a, b): return max(a, min(b, v))
def expo(x): x = clamp(x, 0, 1); return 1 if x >= 1 else 1 - 2**(-10*x)
def cubic(x): x = clamp(x, 0, 1); return 4*x**3 if x < .5 else 1-(-2*x+2)**3/2
def back(x, s=1.6): x = clamp(x, 0, 1) - 1; return 1 + (s+1)*x**3 + s*x**2

# ---- real gesture frames (output seconds) ----
TAP1, TAP2, TAP3 = 5.93, 7.87, 12.70
SWIPES = [(8.33, 8.80), (9.60, 10.13), (11.27, 11.60)]
T_END = 16.95

def interp_series(key, f):  # world matrix at fractional frame f
    s = W[key]; m = s["m"]; k = f - s["start"]
    k = clamp(k, 0, len(m)-1); i = int(k); j = min(i+1, len(m)-1); u = k-i
    return [m[i][q]*(1-u)+m[j][q]*u for q in range(4)]
def mstr(p): a, b, tx, ty = p; return f"matrix({a:.5f},{b:.5f},{-b:.5f},{a:.5f},{tx:.2f},{ty:.2f})"

# ---- fingertip x during swipes (interpolate gaps) ----
def tip(i):
    t = FREE.get(i); return t
def swipe_x(t):
    f = t*FPS; i = int(f)
    a, b = tip(i), tip(i+1)
    if a and b: return a[0]+(b[0]-a[0])*(f-i)
    # nearest known within swipe
    for d in range(1, 6):
        for k in (i-d, i+d):
            if tip(k): return tip(k)[0]
    return None

# ---- carousel angle: 1:1 fingertip drag, then momentum glide to the next clip (never reverses) ----
N = 8; STEP = 2*math.pi/N; R = 300; GAIN = .85/R
def smooth_swipe(a, b):
    fs = [i for i in range(int(a*FPS)-1, int(b*FPS)+2) if FREE.get(i)]
    xs = [FREE[i][0] for i in fs]
    grid = [a + k/BAKE for k in range(int((b-a)*BAKE)+1)]
    def lin(tt):
        f = tt*FPS
        if f <= fs[0]: return xs[0]
        if f >= fs[-1]: return xs[-1]
        for j in range(len(fs)-1):
            if fs[j] <= f <= fs[j+1]: return xs[j] + (xs[j+1]-xs[j])*(f-fs[j])/(fs[j+1]-fs[j])
    raw = [lin(tt) for tt in grid]
    w = [math.exp(-k*k/(2*2.0**2)) for k in range(-6, 7)]; sw = sum(w)
    sm = [sum(w[k+6]*raw[clamp(i+k, 0, len(raw)-1)] for k in range(-6, 7))/sw for i in range(len(raw))]
    d = 1 if sm[-1] >= sm[0] else -1; best = sm[0]; mono = []
    for v in sm:
        best = max(best, v) if d > 0 else min(best, v); mono.append(best)
    return mono
SX = [smooth_swipe(a, b) for a, b in SWIPES]
theta = {}; th = 0.0; vel = 0.0; dt = 1/BAKE; target = None
t = 8.2; cur = None; x0 = th0 = None; px = None
while t <= DUR + 1e-6:
    key = round(t, 4); act = None
    for k, (a, b) in enumerate(SWIPES):
        if a <= t <= b: act = k
    if act is not None:
        x = SX[act][clamp(int(round((t-SWIPES[act][0])*BAKE)), 0, len(SX[act])-1)]
        if cur != act: cur = act; x0 = x; th0 = th; px = x; target = None
        nth = th0 - abs(x - x0)*GAIN; vel = (nth - th)/dt; th = nth
    else:
        if cur is not None:   # release: pick the next slot in the swipe direction, past the momentum throw
            d = 1 if vel >= 0 else -1
            proj = th + vel*.10
            target = (math.floor(proj/STEP)+1)*STEP if d > 0 else (math.ceil(proj/STEP)-1)*STEP
            cur = None
        if target is not None:
            d = 1 if target >= th else -1
            w = 14.0
            acc = -w*w*(th-target) - 2*w*vel
            vel += acc*dt; nth = th + vel*dt
            if (target - nth)*d <= 0 or vel*d < 0:  # never overshoot or travel backwards
                nth = th + max(0, (target-th)*d)*d*.35; vel = (nth-th)/dt
                if abs(target-nth) < 1e-4: nth = target; vel = 0
            th = nth
    theta[key] = th
    t += dt
def TH(t): return theta.get(round(t, 4), 0.0)

# slot that sits at +45 deg (right of front) at TAP3 -> must be the talking clip (p6)
th3 = TH(round(round(TAP3*BAKE)/BAKE, 4))
def slot_at(angle):
    best = None
    for k in range(N):
        a = (k*STEP + th3 - angle + math.pi) % (2*math.pi) - math.pi
        if best is None or abs(a) < best[0]: best = (abs(a), k)
    return best[1]
k_right = slot_at(STEP)
REST = [2, 5, 7, 1, 8, 3, 4]
ORDER = [None]*N; ORDER[k_right] = 6
it = iter(REST)
for k in range(N):
    if ORDER[k] is None: ORDER[k] = next(it)
print("theta at tap3 (deg)", round(math.degrees(th3), 1), "right slot", k_right, "order", ORDER)

js = []
def S(sel, tt, props): js.append(f'tl.set("{sel}",{json.dumps(props)},{tt:.4f});')

for f in range(0, int(DUR*BAKE)+1):
    tt = f/BAKE; fr = tt*FPS
    if fr <= 95: S("#desk", tt, {"transform": mstr(interp_series("desk", fr))})
    if fr >= 105: S("#wall", tt, {"transform": mstr(interp_series("wall", fr))})

# carousel per baked frame
def to_ref(pt, tsec, key="wall"):
    a, b, tx, ty = interp_series(key, tsec*FPS)
    x, y = pt[0]-tx, pt[1]-ty; det = a*a+b*b
    return ((a*x + b*y)/det, (-b*x + a*y)/det)
_t3 = FREE.get(int(round(12.70*30))) or [766, 462]
_r3 = to_ref(_t3, 12.70)
RC = (round(_r3[0] - math.sin(STEP)*R, 1), round(_r3[1] + 158, 1))
print("ring centre", RC)
FOLD = tuple(round(v,1) for v in to_ref(FREE.get(int(round(7.87*30))) or [680, 656], 7.87))
O1 = to_ref(FREE.get(int(round(5.93*30))) or [558, 606], 5.93)
print("fold", FOLD, "tap1 ref", O1)                     # ring centre in wall-REF coords
SEL = 6
for f in range(int(8.2*BAKE), int(DUR*BAKE)+1):
    tt = f/BAKE; th = TH(tt)
    s3 = expo((tt-TAP3)/.75)          # selection progress
    for k, clip in enumerate(ORDER):
        a = k*STEP + th; z = math.cos(a); sx = math.sin(a)
        # emerge: panels stream out of the TRIP folder point as the finger sweeps
        order_out = ((k - round(-th/STEP)) % N)
        e = expo((tt - SWIPES[0][0] - .04*order_out)/.55)
        x = sx*R; y = -(1-z)*24
        sc = .62 + .38*((z+1)/2)**1.6
        fx = .5 + .5*abs(z); sk = -sx*7
        op = clamp((z+.45)/.55, 0, 1); shade = clamp((1-z)*.55, 0, .75)
        if clip == SEL:
            x = x*(1-s3); y = y*(1-s3) - 95*s3
            sc = sc*(1-s3) + 1.38*s3; fx = fx*(1-s3) + s3; sk *= (1-s3)
            op = op*(1-s3) + s3; shade *= (1-s3); zi = 400 if s3 > 0 else int(100+z*100)
        else:
            op *= 1-s3; sc *= 1-.12*s3; zi = int(100+z*100)
        # emerge blend from folder point (FOLD) to ring
        x = x*e + (FOLD[0]-RC[0])*(1-e)
        y = y*e + (FOLD[1]-RC[1])*(1-e)
        sc *= .2+.8*e; op *= clamp(e*3.0, 0, 1)
        S(f"#pn{clip}", tt, {"x": round(x, 2), "y": round(y, 2), "scaleX": round(sc*fx, 4), "scaleY": round(sc, 4),
                             "skewY": round(sk, 3), "opacity": round(op, 3), "zIndex": zi})
        S(f"#pn{clip} .shade", tt, {"opacity": round(shade, 3)})
    S("#hud", tt, {"opacity": round(1-.92*s3, 3)})


A = json.load(open(os.path.join(HERE, "anchors.json")))["card"]
for f in range(int(3.7*BAKE), int(6.3*BAKE)+1):
    fr = f/BAKE*FPS - A["start"]; i = int(clamp(fr, 0, len(A["x"])-2)); u = clamp(fr - i, 0, 1)
    S("#cAnc", f/BAKE, {"x": round(A["x"][i]*(1-u)+A["x"][i+1]*u, 2), "y": round(A["y"][i]*(1-u)+A["y"][i+1]*u, 2)})
for k in range(0, 33):
    tt = 4.25 + k*.045; v = round(100*cubic(k/32)); js.append(f'tl.set("#pct",{{textContent:"{v}%"}},{tt:.4f});')
# tap ripples follow the real fingertip (screen space)
def tip_at(tsec):
    i = int(round(tsec*FPS))
    for d in range(0, 6):
        for k in (i-d, i+d):
            if FREE.get(k): return FREE[k]
    return [540, 700]
RIP = {"r1": tip_at(TAP1), "r2": tip_at(TAP2), "r3": tip_at(TAP3)}
print("ripples", RIP)

PW, PH = 225, 400
PANELS = "\n".join(
    f'<div class="pn" id="pn{c}"><video id="v{c}" src="media/p{c}.mp4" muted playsinline data-start="8.2" data-duration="{DUR-8.2:.2f}" data-track-index="{c+1}"></video><div class="gloss"></div><div class="shade"></div></div>'
    for c in ORDER)
FOLDER = '<svg viewBox="0 0 64 50" width="86" height="68"><path d="M3 9a5 5 0 0 1 5-5h15l6 6h27a5 5 0 0 1 5 5v28a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5z" fill="#4f9fe0"/><path d="M3 16h58v27a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5z" fill="#6cb6f0"/></svg>'
WIFI = '<svg viewBox="0 0 24 24" width="26" height="26"><path d="M2 8.5a15 15 0 0 1 20 0M5.5 12a10 10 0 0 1 13 0M9 15.5a5 5 0 0 1 6 0" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><circle cx="12" cy="19" r="1.6" fill="currentColor"/></svg>'
SRCH = '<svg viewBox="0 0 24 24" width="24" height="24"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M15.5 15.5L21 21" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'
BATT = '<svg viewBox="0 0 30 16" width="34" height="18"><rect x="1" y="1" width="25" height="14" rx="4" fill="none" stroke="currentColor" stroke-width="1.8"/><rect x="4" y="4" width="17" height="8" rx="2" fill="currentColor"/><rect x="27.5" y="5" width="2" height="6" rx="1" fill="currentColor"/></svg>'
CTRL = '<svg viewBox="0 0 24 24" width="24" height="24"><rect x="3" y="4" width="18" height="7" rx="3.5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="16.5" cy="7.5" r="2" fill="currentColor"/><rect x="3" y="13" width="18" height="7" rx="3.5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="7.5" cy="16.5" r="2" fill="currentColor"/></svg>'

# Finder laid out so the TRIP folder (middle column, top row) sits under the TAP2 fingertip (652,604 in REF coords)
FX, FY = FOLD[0]-363, FOLD[1]-108     # window top-left in REF coords
CARD = tuple(round(v,1) for v in to_ref((672, 1470), 2.0, "desk"))   # picked card -> TRIP
CARDW = tuple(round(v,1) for v in to_ref((574, 1470), 2.0, "desk"))  # other card -> WORK
print("cards", CARD, CARDW)

html = f'''<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920"><title>AR SD Card Reel</title>
<script src="gsap.min.js"></script><style>
@font-face {{ font-family:"Inter Tight"; src:url("fonts/InterTight.ttf") format("truetype"); font-weight:100 900; }}
body{{margin:0;background:#000}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:#000;font-family:"Inter Tight",sans-serif;color:#eef2f6}}
#plate,#hands{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
.layer{{position:absolute;left:0;top:0;width:1080px;height:1920px;transform-origin:0 0}}
.glass{{position:absolute;background:linear-gradient(160deg,rgba(74,80,92,.52),rgba(24,26,32,.50));border:1.5px solid rgba(255,255,255,.22);border-radius:26px;
 backdrop-filter:blur(24px) saturate(.9);-webkit-backdrop-filter:blur(24px) saturate(.9);box-shadow:0 26px 70px rgba(0,0,0,.5),inset 0 1px 0 rgba(255,255,255,.2)}}
#hud{{position:absolute;left:0;right:0;top:0;height:520px;text-align:center}}
#date{{position:absolute;top:250px;width:100%;font-size:26px;font-weight:500;letter-spacing:.2px;line-height:1;color:rgba(236,240,246,.85);text-shadow:0 1px 10px rgba(0,0,0,.6)}}
#clock{{position:absolute;top:276px;width:100%;font-size:98px;font-weight:700;line-height:.9;letter-spacing:-4px;color:rgba(240,243,248,.92);text-shadow:0 2px 18px rgba(0,0,0,.55),0 0 30px rgba(170,205,240,.3)}}
#clock span{{display:inline-block;transform:skewX(-7deg)}}
#status{{position:absolute;top:376px;width:100%;display:flex;justify-content:center;align-items:center;gap:34px;color:rgba(232,238,246,.78);font-size:24px;font-weight:500}}
#status>*{{display:inline-flex}}
#dCard{{left:{CARD[0]-70}px;top:{CARD[1]-470}px;width:236px;height:300px;padding:12px;box-sizing:border-box;transform-origin:50% 100%}}
#dCard img{{width:210px;height:176px;object-fit:cover;border-radius:16px;display:block}}
#dCard .t{{font-size:30px;font-weight:700;margin:12px 4px 0}}#dCard .s{{font-size:18px;color:rgba(230,235,242,.65);margin:3px 4px}}
#dLead{{position:absolute;left:{CARD[0]-1}px;top:{CARD[1]-160}px;width:2px;height:150px;transform-origin:50% 100%;background:linear-gradient(rgba(170,215,255,0),rgba(170,215,255,.9));box-shadow:0 0 10px rgba(150,205,255,.8)}}
#wCard{{left:{CARDW[0]-196}px;top:{CARDW[1]-300}px;width:206px;height:112px;padding:16px 18px;box-sizing:border-box;transform-origin:80% 100%;display:flex;gap:14px;align-items:center}}
#wCard .t{{font-size:26px;font-weight:700}}#wCard .s{{font-size:16px;color:rgba(230,235,242,.62);margin-top:2px}}
#wLead{{position:absolute;left:{CARDW[0]-1}px;top:{CARDW[1]-188}px;width:2px;height:178px;transform-origin:50% 100%;background:linear-gradient(rgba(170,215,255,0),rgba(170,215,255,.7));box-shadow:0 0 8px rgba(150,205,255,.6)}}
#wDot{{position:absolute;left:{CARDW[0]-6}px;top:{CARDW[1]-6}px;width:12px;height:12px;border-radius:50%;background:#dff1ff;box-shadow:0 0 12px 4px rgba(140,200,255,.6)}}
#dDot{{position:absolute;left:{CARD[0]-8}px;top:{CARD[1]-8}px;width:16px;height:16px;border-radius:50%;background:#dff1ff;box-shadow:0 0 16px 6px rgba(140,200,255,.75)}}
#finder{{left:{FX}px;top:{FY}px;width:600px;height:300px;overflow:hidden;transform-origin:363px 108px}}
#side{{position:absolute;left:0;top:0;bottom:0;width:158px;background:rgba(255,255,255,.05);border-right:1px solid rgba(255,255,255,.08);padding:58px 0 0 18px;box-sizing:border-box;font-size:18px;color:rgba(230,236,244,.62)}}
#side div{{margin-bottom:15px}}#side .on{{color:#fff;font-weight:600}}
.lights{{position:absolute;left:18px;top:20px;display:flex;gap:8px}}.lights i{{width:13px;height:13px;border-radius:50%;background:rgba(255,255,255,.28)}}
#ftitle{{position:absolute;left:180px;top:15px;font-size:20px;font-weight:600;color:rgba(236,240,246,.85)}}
#grid{{position:absolute;left:182px;top:74px;display:grid;grid-template-columns:repeat(3,128px);gap:26px 10px}}
.fo{{text-align:center;font-size:19px;color:rgba(236,240,246,.85)}}.fo svg{{display:block;margin:0 auto 6px}}
#foTrip{{transform-origin:50% 40%}}
#fGlow{{position:absolute;left:{FOLD[0]-60}px;top:{FOLD[1]-60}px;width:120px;height:120px;border-radius:50%;background:radial-gradient(circle,rgba(190,228,255,.9),rgba(120,190,255,.25) 40%,rgba(0,0,0,0) 70%)}}
.rip{{position:absolute;width:110px;height:110px;margin:-55px 0 0 -55px;border-radius:50%;border:3px solid rgba(200,232,255,.95);box-shadow:0 0 24px rgba(150,210,255,.85),inset 0 0 18px rgba(150,210,255,.5)}}
#ring{{position:absolute;left:{RC[0]}px;top:{RC[1]}px}}
.pn{{position:absolute;left:{-PW//2}px;top:{-PH//2}px;width:{PW}px;height:{PH}px;border-radius:24px;overflow:hidden;border:1.5px solid rgba(255,255,255,.3);box-shadow:0 18px 50px rgba(0,0,0,.55),0 0 26px rgba(150,205,255,.18);background:#111}}
.pn video{{width:100%;height:100%;object-fit:cover;display:block}}
.gloss{{position:absolute;inset:0;background:linear-gradient(155deg,rgba(255,255,255,.16),rgba(255,255,255,0) 38%)}}
.shade{{position:absolute;inset:0;background:#05070a;opacity:0}}
#cAnc{{position:absolute;left:0;top:0}}
#cGlow{{position:absolute;left:-80px;top:-80px;width:160px;height:160px;border-radius:50%;background:radial-gradient(circle,rgba(170,220,255,.55),rgba(120,180,255,.14) 45%,rgba(0,0,0,0) 70%)}}
#loader{{left:-190px;top:-236px;width:380px;height:112px;padding:20px 24px;box-sizing:border-box;transform-origin:50% 120%}}
#loader .l1{{font-size:20px;color:rgba(230,236,244,.68);line-height:1}}
#loader .l2{{display:flex;justify-content:space-between;align-items:baseline;font-size:30px;font-weight:700;margin-top:10px;line-height:1}}
#pct{{font-variant-numeric:tabular-nums}}
#bar{{position:absolute;left:24px;right:24px;bottom:18px;height:6px;border-radius:4px;background:rgba(255,255,255,.14);overflow:hidden}}
#fill{{width:100%;height:100%;transform-origin:0 50%;background:linear-gradient(90deg,#86c8f5,#e9f6ff);box-shadow:0 0 14px #8fd0ff;transform:scaleX(0)}}
#fade{{position:absolute;inset:0;background:#000;opacity:0}}
#dCard,#dLead,#dDot,#wCard,#wLead,#wDot,#loader,#cGlow,#finder,#fGlow,.rip,.pn,#date,#clock,#status{{opacity:0}}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-width="1080" data-height="1920" data-duration="{DUR}">
 <video id="plate" src="media/plate.mp4" muted playsinline data-start="0" data-duration="{DUR}" data-track-index="0"></video>
 <div class="layer" id="desk"><div id="wLead"></div><div id="wDot"></div><div class="glass" id="wCard"><svg viewBox="0 0 64 50" width="54" height="42"><path d="M3 9a5 5 0 0 1 5-5h15l6 6h27a5 5 0 0 1 5 5v28a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5z" fill="#8a96a8"/><path d="M3 16h58v27a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5z" fill="#aab6c6"/></svg><div><div class="t">WORK</div><div class="s">Client projects</div></div></div><div id="dLead"></div><div id="dDot"></div>
  <div class="glass" id="dCard"><img src="media/p3.jpg" decoding="sync"><div class="t">TRIP</div><div class="s">Singapore · 8 clips</div></div></div>
 <div id="cAnc"><div id="cGlow"></div><div class="glass" id="loader"><div class="l1">Reading SD card</div><div class="l2"><span>TRIP</span><span id="pct">0%</span></div><div id="bar"><div id="fill"></div></div></div></div>
 <div class="layer" id="wall">
  <div class="glass" id="finder">
   <div id="side"><div>AirDrop</div><div>Recents</div><div>Desktop</div><div class="on">SD Card</div><div>Downloads</div></div>
   <div class="lights"><i></i><i></i><i></i></div><div id="ftitle">SD Card</div>
   <div id="grid"><div class="fo">{FOLDER}Day 1</div><div class="fo" id="foTrip">{FOLDER}<b>TRIP</b></div><div class="fo">{FOLDER}Day 2</div>
    <div class="fo">{FOLDER}Day 3</div><div class="fo">{FOLDER}Raw</div><div class="fo">{FOLDER}Audio</div></div>
  </div>
  <div id="fGlow"></div>
  <div id="ring">{PANELS}</div>
 </div>
 <div id="hud"><div id="date">Thursday, 26 November</div><div id="clock"><span>11:11</span></div>
  <div id="status"><span>{BATT}</span><span>{WIFI}</span><span>{SRCH}</span><span>{CTRL}</span></div></div>
 <video id="hands" src="media/hands.webm" muted playsinline data-start="0" data-duration="{DUR}" data-track-index="20"></video>
 {''.join(f'<div class="rip" id="{k}" style="left:{v[0]}px;top:{v[1]}px"></div>' for k, v in RIP.items())}
 <div id="fade"></div>
</div>
<script>
const tl = gsap.timeline({{paused:true}}); const IN={{immediateRender:false}};
// HUD
tl.fromTo("#date",{{opacity:0,y:18,filter:"blur(8px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:.7,ease:"power3.out",...IN}},.25);
tl.fromTo("#clock",{{opacity:0,y:34,scale:.94,filter:"blur(14px)"}},{{opacity:1,y:0,scale:1,filter:"blur(0px)",duration:.9,ease:"expo.out",...IN}},.35);
tl.fromTo("#status",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.6,ease:"power3.out",...IN}},.6);
// desk: picked card
tl.fromTo("#dDot",{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:.35,ease:"back.out(2.2)",...IN}},.45);
tl.fromTo("#dLead",{{opacity:0,scaleY:0}},{{opacity:1,scaleY:1,duration:.4,ease:"power3.out",...IN}},.58);
tl.fromTo("#wDot",{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:.3,ease:"back.out(2.2)",...IN}},.55);
tl.fromTo("#wLead",{{opacity:0,scaleY:0}},{{opacity:1,scaleY:1,duration:.35,ease:"power3.out",...IN}},.66);
tl.fromTo("#wCard",{{opacity:0,y:24,scale:.7,filter:"blur(10px)"}},{{opacity:1,y:0,scale:1,filter:"blur(0px)",duration:.55,ease:"back.out(1.5)",...IN}},.8);
tl.to(["#wCard","#wLead","#wDot"],{{opacity:0,y:16,scale:.6,duration:.28,ease:"power2.in"}},2.0);
tl.fromTo("#dCard",{{opacity:0,y:40,scale:.6,filter:"blur(14px)"}},{{opacity:1,y:0,scale:1,filter:"blur(0px)",duration:.7,ease:"back.out(1.5)",...IN}},.72);
tl.to("#dCard",{{opacity:0,y:30,scale:.5,filter:"blur(10px)",duration:.3,ease:"power2.in"}},2.12);
tl.to(["#dLead","#dDot"],{{opacity:0,scale:0,duration:.22,ease:"power2.in"}},2.2);
// card in hand -> loader counts to 100%
tl.fromTo("#cGlow",{{opacity:0,scale:.4}},{{opacity:.9,scale:1,duration:.6,ease:"power2.out",...IN}},3.85);
tl.fromTo("#loader",{{opacity:0,y:26,scale:.8,filter:"blur(10px)"}},{{opacity:1,y:0,scale:1,filter:"blur(0px)",duration:.55,ease:"back.out(1.5)",...IN}},3.95);
tl.fromTo("#fill",{{scaleX:0}},{{scaleX:1,duration:1.45,ease:"power2.inOut",...IN}},4.25);
tl.to("#loader",{{opacity:0,y:-20,scale:.9,filter:"blur(8px)",duration:.28,ease:"power2.in"}},{TAP1-.12});
tl.to("#cGlow",{{opacity:0,scale:.6,duration:.35}},{TAP1});
// TAP 1 -> Finder pops out of the tap point
tl.fromTo("#r1",{{opacity:1,scale:.3}},{{opacity:0,scale:1.6,duration:.5,ease:"power2.out",...IN}},{TAP1});
tl.fromTo("#finder",{{opacity:0,scale:.12,filter:"blur(12px)",transformOrigin:"{O1[0]-FX:.1f}px {O1[1]-FY:.1f}px"}},{{opacity:1,scale:1,filter:"blur(0px)",duration:.55,ease:"back.out(1.35)",...IN}},{TAP1+.02});
tl.fromTo("#grid .fo",{{opacity:0,y:18,scale:.8}},{{opacity:1,y:0,scale:1,duration:.4,stagger:.04,ease:"back.out(1.8)",...IN}},{TAP1+.18});
// TAP 2 on TRIP -> folder punches, window collapses into it
tl.fromTo("#r2",{{opacity:1,scale:.3}},{{opacity:0,scale:1.6,duration:.5,ease:"power2.out",...IN}},{TAP2});
tl.to("#foTrip",{{scale:1.22,duration:.12,ease:"power2.out"}},{TAP2});
tl.to("#foTrip",{{scale:1,duration:.2,ease:"power2.inOut"}},{TAP2+.12});
tl.to("#finder",{{transformOrigin:"363px 108px",opacity:0,scale:.08,filter:"blur(10px)",duration:.38,ease:"power3.in"}},{TAP2+.2});
tl.fromTo("#fGlow",{{opacity:0,scale:.3}},{{opacity:.9,scale:1,duration:.25,ease:"power2.out",...IN}},{TAP2+.2});
tl.to("#fGlow",{{opacity:0,scale:1.8,duration:.45,ease:"power2.in"}},{SWIPES[0][0]+.05});
// TAP 3 on the talking clip
tl.fromTo("#r3",{{opacity:1,scale:.3}},{{opacity:0,scale:1.6,duration:.5,ease:"power2.out",...IN}},{TAP3});
// end
tl.fromTo("#fade",{{opacity:0}},{{opacity:1,duration:.62,ease:"power1.in",...IN}},{T_END});
{chr(10).join(js)}
window.__timelines = window.__timelines || {{}}; window.__timelines["main"] = tl;
</script></body></html>'''
open(os.path.join(HERE, "index.html"), "w").write(html)
print("ok sets", len(js))
