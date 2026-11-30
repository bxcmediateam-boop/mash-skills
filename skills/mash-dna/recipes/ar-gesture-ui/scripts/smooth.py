import json,numpy as np
d=json.load(open('track.json'));out={}
for k,rng,thr in (('card',(110,528),0.75),('desk',(0,88),0.7)):
  T={r[0]:r for r in d[k]};idx=np.arange(*rng);xs=[];ys=[];good=[]
  for i in idx:
    r=T.get(int(i))
    if r and len(r)>3 and r[3]>=thr: good.append(i);xs.append(r[1]*2);ys.append(r[2]*2)
  gx=np.interp(idx,good,xs);gy=np.interp(idx,good,ys)
  # reject spikes: median filter 7 then gaussian 9
  def med(a,w=7): p=np.pad(a,w//2,mode='edge');return np.array([np.median(p[i:i+w]) for i in range(len(a))])
  def gau(a,s=3): w=np.exp(-np.arange(-9,10)**2/(2*s*s));w/=w.sum();p=np.pad(a,9,mode='edge');return np.convolve(p,w,'valid')
  gx=gau(med(gx));gy=gau(med(gy))
  out[k]={'start':int(rng[0]),'x':[round(v,1) for v in gx],'y':[round(v,1) for v in gy]}
  print(k,'good',len(good),'/',len(idx),'x range',round(gx.min()),round(gx.max()),'y range',round(gy.min()),round(gy.max()))
json.dump(out,open('anchors.json','w'))
