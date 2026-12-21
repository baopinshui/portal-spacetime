import os,subprocess as sp,shutil,json,cv2,numpy as np
from pathlib import Path
root=Path.cwd().parents[1]
src=[s.split('|') for s in Path('inspect-reply.txt').read_text('utf-8-sig').splitlines()[5:]]
shots=[];prev=None;plan=[];inputs=[]
for section,start,N,keys in [('band',11957,602,[292,342,380,425,470,601]),('metric',12559,543,[0,44,78,108,109,180])]:
 path=Path(section)/'fixed.mp4'
 inputs+=['-i',str(path)]
 row,=[r for r in src if list(map(int,r[:3]))==[0,start,start+N]]
 old=Path(row[6]);dest=old.with_name(Path(row[5]).stem+'_纸带展开保留桌面.mp4')
 assert old.exists()
 plan.append([0,start,start+N,old.as_posix(),dest.as_posix()])
 c=cv2.VideoCapture(str(path))
 assert c.get(5)==60 and c.get(7)==N
 for k in range(N):
  ok,im=c.read()
  assert ok and im.shape==(1080,1920,3)
  if k==0 and prev is not None:
   v=cv2.absdiff(prev,im).mean()
   print('cut',v);assert v<2
  if k in keys:shots.append(cv2.resize(im,(360,202),interpolation=3))
  prev=im
 c.release()
cv2.imwrite('qa.jpg',np.vstack([np.hstack(shots[i:i+3]) for i in range(0,len(shots),3)]),[1,94])
for (tr,a,b,old,dest),group in zip(plan,['band','metric']):
 m=Path(group)/'fixed.mp4'
 if Path(dest).exists():assert Path(dest).read_bytes()==m.read_bytes()
 else:shutil.copyfile(m,dest)
Path('plan.json').write_text(json.dumps(plan,ensure_ascii=False),'utf8')
tail=Path('../desk-keep-context/qa.py').read_text('utf8')
tail=tail[tail.index('ff=next'):].replace('[0:v][1:v][2:v]concat=n=3:v=1:a=0,settb','[0:v][1:v]concat=n=2:v=1:a=0,trim=start_frame=272:end_frame=854,settb').replace('(t,a,b-1)','(t,a-272,b-273)').replace('主曲率与门形状_保留纸面与双窗细框','观察者与门面位置_展开回卷保留桌面')
exec(tail)
