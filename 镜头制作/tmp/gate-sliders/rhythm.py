from verify import *
import time
def flow(files):
 cv2.setNumThreads(1);prev=None;flows=[];diffs=[]
 for f in files:
  cap=cv2.VideoCapture(str(f))
  if not cap.isOpened():raise ValueError(str(f))
  while True:
   ok,im=cap.read()
   if not ok:break
   img=cv2.cvtColor(cv2.resize(im,(256,144),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)
   if prev is not None:
    glow=cv2.absdiff(prev,img);mean=glow.mean()
    if mean>.07:
     field=cv2.calcOpticalFlowFarneback(prev,img,None,.5,2,13,2,5,1.2,0)
     motion=np.hypot(field[:,:,0],field[:,:,1])
     flows.append(float(np.percentile(motion,98)))
    else:flows.append(0.)
    diffs.append(float(mean))
   prev=img
  cap.release()
 return np.array(flows),np.array(diffs)
if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='old':
  fs=[Path(r.rsplit('|',1)[-1]) for r in rows('before.txt') if r.startswith('0|') and int(r.split('|')[1]) in starts[:5]]
 else:fs=out
 v,e=flow(fs);assert len(e)==(1656 if mode=='old' else 2159),len(e)
 np.savez(d/(mode+'.npz'),v=v,e=e)
 for j,t in enumerate([0,376,765,1049,1366]):
  hi=[376,765,1049,1366,1656][j]
  print(j,'p98 flow peak',round(float(np.max(v[t:hi])),2),'peak mean luma diff',round(float(np.max(e[t:hi])),2))
 if mode=='new':
  print('cut differences',[(int(k),round(float(e[k-1]),3)) for k in np.array(starts[1:-1])-starts[0]])
