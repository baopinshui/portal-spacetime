from pathlib import Path
import numpy as np,cv2,subprocess,sys,json,shutil
from imageio_ffmpeg import get_ffmpeg_exe
d=Path('tmp/desk-to-default');start,end=20009,20604
name='第二节_双门归位与默认场景闪切_斜视.mp4'
new=Path('剪辑/视频/绿板署名')/name;prev=new.parent/'第二节_双门与R_a_h滑条.mp4'
tmp=d/'matched.mp4'
def jpg(tag,n):
 data=(d/f'{tag}{n}.jpg').read_bytes()
 return data
def decode(data):return cv2.imdecode(np.frombuffer(data,np.uint8),1)
def transition(k):
 weights=[0,.04,.24,.48,.30,.09,.05,.17,.50,.81,.91,.75,.43,.33,.52,.74,.91,.95,.89,.95,.98,1.,1.]
 a=decode(jpg('d',k));b=decode(jpg('v',k))
 w=weights[k-348];amt=np.sin(np.pi*(k-348)/22)**2
 im=cv2.addWeighted(a,1-w,b,w,0)
 if amt>.015:
  # Short horizontal slips across the entire environment, easing away at both ends.
  blue,green,red=cv2.split(im);s=round(7*amt)
  im=cv2.merge([np.roll(blue,-s,1),green,np.roll(red,s,1)])
  pattern=(k-348)//3;bars=[((79+pattern*133)%950,52,26),((487+pattern*97)%990,31,-31),((790+pattern*47)%980,66,18)]
  for y,h,dx in bars:
   im[y:y+h]=np.roll(im[y:y+h],round(dx*amt),axis=1)
 return cv2.imencode('.jpg',im,[1,98])[1].tobytes()
def compose():
 assert not new.exists(),new
 ff=get_ffmpeg_exe()
 args=[ff,'-loglevel','error','-y','-f','image2pipe','-framerate','60','-c:v','mjpeg','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','6','-preset','veryfast','-crf','15','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',str(tmp)]
 with subprocess.Popen(args,stdin=subprocess.PIPE) as enc:
  for n in range(end-start):enc.stdin.write(jpg('d',n) if n<348 else transition(n) if n<=370 else jpg('v',n))
  enc.stdin.close();assert enc.wait()==0
 c=cv2.VideoCapture(str(tmp));assert [round(c.get(i)) for i in [3,4,5,7]]==[1920,1080,60,595]
 p=cv2.VideoCapture(str(prev));p.set(1,502);ok,pr=p.read();assert ok
 ok,im=c.read();assert ok
 def thumb(f):return cv2.resize(f,(480,270),interpolation=cv2.INTER_AREA).astype(float)
 diff=abs(thumb(pr)-thumb(im)).mean();print('incoming edit mean RGB difference',diff);assert diff<1.5
 for n in [347,372,594]:
  c.set(1,n);ok,f=c.read();assert ok
  corr=np.corrcoef(thumb(f).ravel(),thumb(decode(jpg('d' if n<348 else 'v',n))).ravel())[0,1];assert corr>.99,(n,corr)
 p.release();c.release();shutil.copy2(tmp,new)
def rows(p):return json.loads((d/p).read_text('utf-8-sig').splitlines()[0])['value']['#value'].split(' / ')[4].splitlines()
def verify():
 before=rows('before.txt');after=rows('after.txt');assert sorted(after)==sorted(before+[f'0|{start}|{end}|0|595|1|{new.resolve()}'])
 exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').replace('tmp/chapter-two','tmp/desk-to-default'),{})
 fs=[20009,20205,20342,20369,20425,20603];c=cv2.VideoCapture(str(new))
 for f in fs:
  actual=cv2.imdecode(np.fromfile(str(d/f'pr{f}.png'),np.uint8),1);c.set(1,f-start);ok,src=c.read();assert ok
  a,b=[cv2.resize(v,(480,270),interpolation=cv2.INTER_AREA)[:225] for v in (actual,src)]
  assert np.corrcoef(a.ravel(),b.ravel())[0,1]>.975,f
  if f in (20342,20425):cv2.imencode('.jpg',cv2.resize(actual,(800,450),interpolation=cv2.INTER_AREA),[1,93])[1].tofile(str(d/f'cut{f}.jpg'))
 c.release()
if __name__=='__main__':(compose if sys.argv[1]=='compose' else verify)()
