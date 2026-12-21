import cv2,glob,numpy as np,os
src=glob.glob('../../examples/weyl-flight/*.mp4')
for clip in src:
 v=cv2.VideoCapture(clip);print('Video',clip,v.isOpened(),v.get(cv2.CAP_PROP_FRAME_COUNT),flush=True)
 hits1=[]; hits2=[]
 for i in range(1201):
  if not v.grab():break
  if i<570:continue
  a=v.retrieve()[1]
  y=540
  values=(a[y,:,2]>36)
  spans=np.flatnonzero(np.diff(np.r_[0,values,0]));spans=spans.reshape((-1,2))
  spans=spans[spans[:,1]-spans[:,0]>5]
  for j in range(len(spans)-1):
   x,x1=spans[j];p=spans[j+1,0]
   score=abs(x1-x-133)+abs(p-x1-156)
   if score<50 and a[y,x+30,0]<35:
    hits1.append((score,i,x-297,a[y,x+30,2],a[y,p+65,0]))
  if i>650:
   xs=[(735,1163),(531,720),(446,523),(392,424)]
   score=sum(min((abs(k-u)+abs(m-v) for k,m in spans),default=1e5) for u,v in xs)
   if score<70:
    hits2.append((score,i,spans.tolist()))
 print('first',sorted(hits1)[:6],'second',sorted(hits2)[:4],flush=True)
 v.release()
