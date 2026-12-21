import cv2,os,json,shutil,numpy as np,subprocess as sp
from pathlib import Path
root=Path.cwd().parents[1]
src=[s.split('|') for s in Path('inspect-reply.txt').read_text('utf-8-sig').splitlines()[5:]]
shots=[]; prev=None; plan=[];inputs=[]
for group,start,N,tr,keys,suffix in [
 ('curv',11016,530,0,[150,236,270,379,529],'保留纸面_双窗白框'),
 ('inset',11546,411,2,[0,128,404],'保留纸面衔接'),
 ('band',11957,602,0,[0,80,116,155],'纸面回亮')]:
 path=Path(group)/'fixed.mp4'
 inputs+=['-i',str(path)]
 row,=[r for r in src if list(map(int,r[:3]))==[tr,start,start+N]]
 old=Path(row[6]);dest=old.with_name(row[5].split('_取景')[0].split('.')[0]+'_'+suffix+'.mp4')
 assert old.exists()
 plan.append([tr,start,start+N,old.as_posix(),dest.as_posix()])
 cap=cv2.VideoCapture(str(path))
 assert cap.get(5)==60
 for k in range(N):
  ok,im=cap.read()
  assert ok and im.shape==(1080,1920,3)
  if k==0 and prev is not None:
   d=cv2.absdiff(prev,im).mean()
   print(group,'cut MAE',d)
   assert d<3
  if k in keys:
   print(group,k,'background',round(im[935:955].mean(),2))
   shots.append(cv2.resize(im,(384,216),interpolation=cv2.INTER_AREA))
  if group=='curv' and k==415:
   for x in [44,1066]:
    print('frame',im[297:300,x:x+810].mean())
    assert im[297:300,x:x+810].mean()>235
  prev=im
 assert not cap.read()[0]
 cap.release()
cv2.imwrite('check.jpg',np.vstack([np.hstack(shots[j:j+3]) for j in range(0,len(shots),3)]),[1,94])
for (tr,a,b,old,dest),group in zip(plan,['curv','inset','band']):
 m=Path(group)/'fixed.mp4'
 if Path(dest).exists():assert Path(dest).read_bytes()==m.read_bytes()
 else:shutil.copyfile(m,dest)
Path('plan.json').write_text(json.dumps(plan,ensure_ascii=False),'utf8')
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
g='[0:v][1:v][2:v]concat=n=3:v=1:a=0,settb=1/60,setpts=N'
for a,b,t in json.loads(Path('captions.json').read_text('utf8')):
 g+=",drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,a,b-1)
g+=',scale=1280:720:flags=lanczos,format=yuv420p'
out=root/'视频输出'/'第一节_主曲率与门形状_保留纸面与双窗细框_预览.mp4'
out.parent.mkdir(exist_ok=True)
sp.run([ff,'-loglevel','error','-y',*inputs,'-filter_complex',g,'-r','60','-an','-c:v','libx264','-crf','15','-preset','veryfast','-threads','6','-colorspace','bt709','-color_range','tv','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',out],check=True)
cap=cv2.VideoCapture(str(out))
print(out,cap.get(7),cap.get(5))
cap.set(1,412);cv2.imwrite('preview.jpg',cv2.resize(cap.read()[1],(768,432)))
