#!/usr/bin/env python3
"""Find real TAP and SWIPE frames from tips.json (output of tips.py).
Usage: python3 gestures.py tips.json [--fps 30]
TAP   = index tip moves toward the camera/forward then stops (speed dip after a short jab).
SWIPE = horizontal tip speed > 900 px/s for >= 6 frames.
Prints second timestamps to paste into the generator (TAPS, SWIPES)."""
import json,sys,math
fps=30
if '--fps' in sys.argv: fps=float(sys.argv[sys.argv.index('--fps')+1])
H=json.load(open(sys.argv[1]))['hands']
# free hand = the hand whose tip moves most
tips=[]
for hs in H:
    tips.append(max(hs,key=lambda h:h['tip'][1]*0-h['wrist'][1])['tip'] if hs else None)
def sp(i):
    a,b=tips[i-1],tips[i]
    if not a or not b: return 0,0
    return (b[0]-a[0])*fps,(b[1]-a[1])*fps
sw=[];run=[]
for i in range(1,len(tips)):
    vx,vy=sp(i)
    if abs(vx)>900 and abs(vx)>abs(vy)*1.5: run.append(i)
    else:
        if len(run)>=6: sw.append((round(run[0]/fps,2),round(run[-1]/fps,2),'left' if sp(run[len(run)//2])[0]<0 else 'right'))
        run=[]
taps=[]
for i in range(3,len(tips)-3):
    v=[math.hypot(*sp(k)) for k in range(i-3,i+4)]
    if max(v[:3])>500 and v[3]<120 and v[4]<160 and (not taps or i/fps-taps[-1]>0.6) and not any(a-0.2<=i/fps<=b+0.2 for a,b,_ in sw):
        taps.append(round(i/fps,2))
print('TAPS   =',taps); print('SWIPES =',sw)
print('Check each one on the frame (ffmpeg -ss T -frames:v 1) before baking events.')
