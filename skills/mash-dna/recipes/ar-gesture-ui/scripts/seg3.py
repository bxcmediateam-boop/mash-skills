import cv2,numpy as np,mediapipe as mp
from mediapipe.tasks.python import vision,BaseOptions
seg=vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=BaseOptions(model_asset_path='seg.tflite'),running_mode=vision.RunningMode.VIDEO,output_confidence_masks=True))
cap=cv2.VideoCapture('track_src.mp4');mk=cv2.VideoCapture('mask.avi');W,H=540,960
out=cv2.VideoWriter('mask3.avi',cv2.VideoWriter_fourcc(*'FFV1'),30,(W,H),False);i=0;prev=None
while True:
  ok,f=cap.read();ok2,g=mk.read()
  if not ok:break
  r=seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(f,cv2.COLOR_BGR2RGB)),int(i*1000/30))
  cm=r.confidence_masks;skin=cm[2].numpy_view()+cm[3].numpy_view();cloth=cm[4].numpy_view()
  body=np.clip(skin+cloth*0.0,0,1)
  body=cv2.resize(body,(W,H))
  gate=cv2.cvtColor(g,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
  gate=cv2.GaussianBlur(cv2.dilate((gate>0.1).astype(np.uint8)*255,np.ones((25,25)),1),(31,31),0)/255.
  m=np.clip(body*np.maximum(gate,0.0+1.0),0,1)
  m=np.clip((m-0.35)/0.3,0,1)
  if prev is not None: m=0.6*m+0.4*prev
  prev=m
  out.write((cv2.GaussianBlur(m,(5,5),0)*255).astype(np.uint8));i+=1
out.release();print(i)
