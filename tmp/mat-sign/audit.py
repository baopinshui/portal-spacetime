from setup import *
import json,cv2,numpy as np
rows=json.loads(read(B/'before.txt').splitlines()[0])['value']['#value'].split(' / ')[4].splitlines()
paths=['seam-audit/intro/fixed','seam-audit/props/fixed','seam-audit/hyper/fixed','paper-grid/fold/fixed','seam-audit/flat/fixed','seam-audit/local/fixed','seam-audit/curv/fixed','seam-audit/inset/fixed','seam-audit/band/fixed','induced-metric/movie','metric-time/movie','metric-orbit/movie','pacing-0353/orbit/fixed','pacing-0353/observers/fixed','stress21/master','paper-collapse/palette','paper-collapse/collapse','chapter-two/lead','chapter-two/title','chapter-two-retime/lead','hyper-gate/master','gate-paper-fade/return','w-leaves/master']
clips=[]
for row in rows:
 tr,a,b,ip,op,speed,old=row.split('|');a,b=int(a),int(b)
 if 3623<=a<17849 and int(tr)==(1 if a==11512 else 0) and Path(old).suffix=='.mp4':clips.append((a,b,int(tr),Path(old)))
clips.sort();assert len(clips)==len(paths)==23
def media(n):return B/(paths[n]+'.mp4')
def info(c):return tuple(int(round(c.get(i))) for i in [3,4,5,7])
def grab(c,k):c.set(1,k);ok,im=c.read();assert ok,k;return im
def audit(n):
 a,b,tr,orig=clips[n];p=media(n);c=cv2.VideoCapture(str(orig));v=cv2.VideoCapture(str(p))
 assert info(c)==info(v),(n,orig,info(c),info(v));L=info(c)[3]
 scores=[]
 for k in sorted(set([0,b-a-1,L-1,*map(int,np.linspace(.06*(b-a),.94*(b-a),9))])):
  small=lambda im:cv2.resize(im,(320,180),interpolation=cv2.INTER_AREA).astype('float32')
  old,new=small(grab(c,k)),small(grab(v,k))
  d=np.abs(old-new);corr=float(np.corrcoef(old.ravel(),new.ravel())[0,1]) if np.std(old)>2 else 1
  scores.append((k,round(d.mean().item(),3),round(corr,5)))
  if corr<.994 or d.mean()>2.55:
   cv2.imencode('.jpg',np.uint8(np.hstack([old,new])))[1].tofile(str(B/f'compare{n}-{k}.jpg'))
 c.release();v.release()
 print(n,orig.name,'frames',L,'worst',max(scores,key=lambda x:x[1]),'corr',min(x[2] for x in scores),flush=True)
 (B/f'qa{n}.json').write_text(json.dumps(scores))
def approved():
 im=cv2.imdecode(np.fromfile(str(O/'desk-signature-outline/marked223.png'),np.uint8),1).astype('float32')
 cl=cv2.imdecode(np.fromfile(str(O/'desk-signature-outline/clean223.png'),np.uint8),1).astype('float32')
 c=cv2.VideoCapture(str(media(0)));old=cv2.VideoCapture(str(clips[0][3]))
 # Recover difference across compressed versions on the same frame.
 delta=grab(c,223).astype('float32')-grab(old,223);mark=im-cl;mask=np.max(mark,axis=2)>12
 slope=np.sum(delta[mask]*mark[mask])/np.sum(mark[mask]**2);print('approved stroke pixels',mask.sum(),'actual / approved',round(float(slope),3));assert .72<slope<1.20
 cv2.imencode('.jpg',cv2.resize(grab(c,223),(960,540)))[1].tofile(str(B/'preview.jpg'));c.release();old.release()
if __name__=='__main__':
 for arg in sys.argv[1:]:
  if arg=='approved':approved()
  else:audit(int(arg))
