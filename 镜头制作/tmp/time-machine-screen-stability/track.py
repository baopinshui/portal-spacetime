from pathlib import Path
import cv2,numpy as np,sys,json
d=Path(__file__).parent
old=Path('tmp/time-machine-steady-window')
def track(im):
 # Isolate the dark front clock face; the bright changing digits form internal holes.
 mask=(im.max(2)<112).astype('uint8')*255;mask[:150,:350]=0
 contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
 boxes=[]
 for c in contours:
  x,y,w,h=cv2.boundingRect(c);area=cv2.contourArea(c)
  if 550<x+w/2<1550 and 220<y+h/2<950 and 150<w<850 and 80<h<670 and area>13000:
   q=cv2.approxPolyDP(c,cv2.arcLength(c,True)*.014,True).reshape(-1,2)
   if len(q)==4:boxes.append((area,q.astype(float)))
 if not boxes: return None
 q=max(boxes,key=lambda a:a[0])[1];q=q[np.argsort(np.arctan2(q[:,1]-q[:,1].mean(),q[:,0]-q[:,0].mean()))]
 return q
def filename(k):
 j=int(k>=2207); return old/f'part{j}'/f'f{k-j*2207:04}.jpg'
if __name__=='__main__':
 data={}
 for k in range(2130,2260):
  f=filename(k) if len(sys.argv)<2 else Path(sys.argv[1])/f'f{k:04}.jpg'
  if not f.exists():continue
  q=track(cv2.imdecode(np.fromfile(f,np.uint8),cv2.IMREAD_COLOR))
  if q is not None:data[k]=q.tolist()
 (d/('before.json' if len(sys.argv)<2 else 'after.json')).write_text(json.dumps(data))
 for k in range(2150,2253,3):
  if k in data:
   q=np.array(data[k]);print(k,q.mean(0),np.ptp(q,axis=0))
