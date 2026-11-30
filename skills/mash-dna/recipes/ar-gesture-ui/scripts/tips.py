import cv2,json,numpy as np,mediapipe as mp
from mediapipe.tasks.python import vision,BaseOptions
det=vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(base_options=BaseOptions(model_asset_path='hand_landmarker.task'),running_mode=vision.RunningMode.VIDEO,num_hands=2,min_hand_detection_confidence=.3,min_hand_presence_confidence=.3,min_tracking_confidence=.3))
cap=cv2.VideoCapture('track_src.mp4');mk=cv2.VideoCapture('mask3.avi')
W,H=540,960;prev=None;cam=[[[1,0,0],[0,1,0]]];hands=[];i=0
lk=dict(winSize=(21,21),maxLevel=3,criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,30,.01))
while True:
  ok,f=cap.read();_,m=mk.read()
  if not ok:break
  g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY);hm=cv2.cvtColor(m,cv2.COLOR_BGR2GRAY)
  r=det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(f,cv2.COLOR_BGR2RGB)),int(i*1000/30))
  hs=[]
  for lm,hd in zip(r.hand_landmarks,r.handedness):
    P=[[round(p.x*1080,1),round(p.y*1920,1)] for p in lm]
    hs.append({'side':hd[0].category_name,'tip':P[8],'thumb':P[4],'wrist':P[0],'mcp':P[5],'pts':P})
  hands.append(hs)
  if prev is not None:
    bg=(cv2.dilate(hm,np.ones((25,25)))<30).astype(np.uint8)*255
    p0=cv2.goodFeaturesToTrack(prev,400,.01,8,mask=pbg)
    if p0 is not None and len(p0)>20:
      p1,st,_=cv2.calcOpticalFlowPyrLK(prev,g,p0,None,**lk)
      a,b=p0[st==1],p1[st==1]
      M,inl=cv2.estimateAffinePartial2D(a,b,method=cv2.RANSAC,ransacReprojThreshold=2)
      Mx=M.tolist() if M is not None else [[1,0,0],[0,1,0]]
    else: Mx=[[1,0,0],[0,1,0]]
    cam.append(Mx)
  prev=g;pbg=(cv2.dilate(hm,np.ones((25,25)))<30).astype(np.uint8)*255;i+=1
json.dump({'hands':hands,'cam':cam},open('tips.json','w'));print(i)
