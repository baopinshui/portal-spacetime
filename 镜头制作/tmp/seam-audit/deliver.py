from pathlib import Path
import cv2,numpy as np,json,sys,shutil,re
d=Path('tmp/seam-audit')
rows=[l.split('|',3) for l in (d/'items.txt').read_text(encoding='utf-8-sig').splitlines()]
jobs=dict(zip(['intro','props','hyper','fold','flat','local','curv','inset','band'],[3623,4339,7240,8074,9198,10019,10982,11512,11923]))
cv2.setNumThreads(2)
def entry(name):
 tr,a,b,p=next(r for r in rows if int(r[1])==jobs[name] and (r[0]=='1' if name=='inset' else r[0]=='0'))
 return int(tr),int(a),int(b),Path(p)
def media(name): return d/name/'fixed.mp4'
def audit(name):
 tr,a,b,p=entry(name); old=cv2.VideoCapture(str(p)); new=cv2.VideoCapture(str(media(name)))
 assert old.isOpened() and new.isOpened(),name
 assert [round(new.get(i)) for i in [3,4,5,7]]==[1920,1080,60,b-a],name
 stats=[]
 for n in sorted(set([0,b-a-1]+[int(t*(b-a-1)) for t in np.linspace(.03,.97,15)])):
  imgs=[]
  for cap in (old,new):
   cap.set(1,n);ok,im=cap.read();assert ok,(name,n)
   imgs.append(cv2.resize(im,(320,180),interpolation=cv2.INTER_AREA).astype('float32'))
  u,v=imgs;corr=np.corrcoef(u.ravel(),v.ravel())[0,1];avg=np.abs(u-v).mean()
  stats.append([n,round(float(corr),5),round(float(avg),3)])
  if corr<.998 or avg>1.65:
   cv2.imencode('.jpg',np.hstack(imgs).astype('uint8'),[1,95])[1].tofile(str(d/name/f'check{n}.jpg'))
 old.release();new.release()
 (d/name/'qa.json').write_text(json.dumps(stats))
 print(name, 'minimum correlation',min(t[1] for t in stats),'maximum mean deviation',max(t[2] for t in stats),'worst frames',sorted(stats,key=lambda t:t[1])[:3],flush=True)
if __name__=='__main__':
 if sys.argv[1]=='audit':
  for name in sys.argv[2:]:audit(name)
 elif sys.argv[1]=='stage':
  paths=[]
  for name in jobs:
   t,a,b,p=entry(name)
   assert (d/name/'qa.json').exists(),name
   dest=p.with_stem(p.stem+'_接缝修正');assert not dest.exists(),dest
   shutil.copyfile(media(name),dest)
   paths.append([p.name,dest.name,a,b,t])
  template=Path('tmp/desk-halves/link.jsx').read_text(encoding='utf-8-sig')
  out=re.sub(r'var paths=.*?, media=',lambda m:'var paths='+json.dumps(paths,ensure_ascii=False)+', media=',template)
  (d/'link.jsx').write_text(out,encoding='utf-8-sig')
  state=(d/'state.jsx').read_text(encoding='utf-8-sig');(d/'check-link.jsx').write_text(state.replace('items.txt','linked.txt'),encoding='utf-8-sig')
  (d/'after').mkdir(exist_ok=True)
  frames=[4230,5516,5730,7656,8635,9855,10018,10230,11130,11505,11717,12223]
  exp=(d/'survey.jsx').read_text(encoding='utf-8-sig')
  (d/'proof.jsx').write_text(re.sub(r'var frames=\[.*?\]',lambda m:'var frames='+str(frames),exp).replace('/timeline/p','/after/p'),encoding='utf-8-sig')
