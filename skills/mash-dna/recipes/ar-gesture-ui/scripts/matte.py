import cv2,numpy as np,mediapipe as mp
from mediapipe.tasks.python import vision,BaseOptions
opt=vision.HandLandmarkerOptions(base_options=BaseOptions(model_asset_path='hand_landmarker.task'),running_mode=vision.RunningMode.VIDEO,num_hands=2,min_hand_detection_confidence=.3,min_hand_presence_confidence=.3,min_tracking_confidence=.3)
det=vision.HandLandmarker.create_from_options(opt)
cap=cv2.VideoCapture('track_src.mp4');W,H=540,960
out=cv2.VideoWriter('mask.avi',cv2.VideoWriter_fourcc(*'FFV1'),30,(W,H),False)
BONES=[(0,1),(1,2),(2,3),(3,4),(5,6),(6,7),(7,8),(9,10),(10,11),(11,12),(13,14),(14,15),(15,16),(17,18),(18,19),(19,20),(0,5),(0,17),(5,9),(9,13),(13,17)]
i=0;last=[];miss=0;stats=0
while True:
  ok,f=cap.read()
  if not ok:break
  r=det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(f,cv2.COLOR_BGR2RGB)),int(i*1000/30))
  hands=[np.array([[p.x*W,p.y*H] for p in lm]) for lm in r.hand_landmarks]
  if hands: last=hands;miss=0;stats+=1
  else:
    miss+=1
    if miss<=4: hands=last
  m=np.zeros((H,W),np.uint8)
  for P in hands:
    s=np.linalg.norm(P[0]-P[9])
    for a,b in BONES: cv2.line(m,tuple(P[a].astype(int)),tuple(P[b].astype(int)),255,max(3,int(s*(.30 if a in(0,) or b in(0,) else .24))))
    cv2.fillConvexPoly(m,cv2.convexHull(P[[0,1,2,5,9,13,17]].astype(np.int32)),255)
    for k in (4,8,12,16,20): cv2.circle(m,tuple(P[k].astype(int)),max(2,int(s*.12)),255,-1)
    d=P[0]-P[9];d=d/ (np.linalg.norm(d)+1e-6)
    cv2.line(m,tuple(P[0].astype(int)),tuple((P[0]+d*s*4).astype(int)),255,max(4,int(s*.85)))
  m=cv2.GaussianBlur(cv2.dilate(m,np.ones((3,3)),1),(9,9),0)
  out.write(m);i+=1
out.release();print('frames',i,'detected',stats)
