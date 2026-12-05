from pathlib import Path
r=Path('tmp/paper-collapse')
p=r/'compose.py'
s=p.read_text(encoding='utf-8-sig')
assert s.count('overlay=1415:360')==1
s=s.replace('overlay=1415:360','overlay=1030:360')
p.write_text(s,encoding='utf-8')
exec(s[:s.index('import sys')])
f=compose((737,1292,'第一节_空间网格持续内流_红叉左移'))
def cross_center(file,frame):
 cap=cv2.VideoCapture(str(file));cap.set(cv2.CAP_PROP_POS_FRAMES,frame);ok,img=cap.read();cap.release();assert ok
 mask=(img[:,:,2]>193)&(img[:,:,1]<55)&(img[:,:,0]<62)
 y,x=np.where(mask & (np.indices(mask.shape)[1]>960))
 return (float(np.median(x)),float(np.median(y)))
prev=out/'第一节_空间网格持续内流.mp4'
for frame in (236,554):
 before=np.array(cross_center(prev,frame));after=np.array(cross_center(f,frame))
 print(frame,before,after,flush=True)
 assert np.max(np.abs(after-before-[-385,0]))<4
assert not (out/f.name).exists()
f.rename(out/f.name)
