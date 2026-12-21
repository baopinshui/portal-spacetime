from pathlib import Path
import cv2, numpy as np, os, json, subprocess as sp, sys,time
from concurrent.futures import ThreadPoolExecutor
from icc import preserve_icc
W=Path(__file__).resolve().parent
sys.path.insert(0,str(W.parent/'film-parameter-overlay'))
from list import clips
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
groups=[('steady-plane-passage',0),('steady-plane-passage',503),('rim-orbit-sequence',0),('neck-light-lap',304),('neck-light-lap',451),('neck-light-lap',755),('neck-light-lap',1046),('neck-light-lap',1311),('outer-rim-ba',0),('orbit-back-follow',0),('rim-8192',0),('cone-readability',0)]
def job(i):
 c=clips[i];src=Path(c['path'])
 return dict(i=i,a=c['a'],b=c['b'],path=str(src),new=str(src.parent/'第二节纸面修订'/(src.stem+'_贴面三角.mp4')))
plan=[job(i) for i in range(77,89)]
(W/'triangle-jobs.json').write_text(json.dumps(plan,ensure_ascii=False),encoding='utf8')
M=np.float32([[.2126,.7152,.0722],[-.114572,-.385428,.5],[.5,-.454153,-.045847]])*np.float32([219/255,224/255,224/255])[:,None]
def apply(yuv,old,new,x,y):
 # Extend to complete chroma samples. Keep Lanczos/chroma fringes of surrounding decoded picture.
 height,width=old.shape[:2]; l=x&1;t=y&1;r=(x+width)&1;b=(y+height)&1
 change=np.max(cv2.absdiff(old,new),axis=2)
 mask=cv2.dilate(np.uint8(change>2),np.ones((5,5),np.uint8)).astype(np.float32)
 mask=cv2.GaussianBlur(mask,(5,5),.85)
 xx=x-l;yy=y-t
 rgb=cv2.copyMakeBorder(new,t,b,l,r,cv2.BORDER_REPLICATE)
 weight=cv2.copyMakeBorder(mask,t,b,l,r,cv2.BORDER_CONSTANT,value=0)
 H,L=weight.shape
 # cv2.transform on uint8 would saturate the signed chroma components.
 vals=cv2.transform(rgb.astype(np.float32),M)+np.float32([16,128,128])
 source=yuv[:2073600].reshape(1080,1920)[yy:yy+H,xx:xx+L]
 source[:]=np.rint(source+(vals[:,:,0]-source)*weight).clip(16,235)
 mw=cv2.resize(weight,(L//2,H//2),interpolation=cv2.INTER_AREA)
 for k in (0,1):
  plane=yuv[2073600+k*518400:2073600+(k+1)*518400].reshape(540,960)[yy//2:(yy+H)//2,xx//2:(xx+L)//2]
  comp=cv2.resize(vals[:,:,k+1],(L//2,H//2),interpolation=cv2.INTER_AREA)
  plane[:]=np.rint(plane+(comp-plane)*mw).clip(16,240)
def encode(j):
 i=j['i'];name,start=groups[i-77];src=Path(j['path']);dst=Path(j['new']);dst.parent.mkdir(exist_ok=True)
 spans=j['b']-j['a']
 def applicable(n):return not((i==77 and n<285) or (i==88 and n>=28))
 for n in range(start,start+spans):
  if applicable(n):
   f=W/name/'ink-final'/('%04d.json'%n)
   while not f.exists():time.sleep(.5)
 temp=dst.with_suffix('.partial.mp4')
 raw=['-f','rawvideo','-pix_fmt','yuv420p']
 enc=sp.Popen([ff,'-loglevel','error','-y',*raw,'-s','1920x1080','-r','60','-colorspace','bt709','-color_range','tv','-i','-','-vf','setsar=1','-an','-c:v','libx264','-preset','veryfast','-crf','9','-threads','4','-colorspace','bt709','-color_range','tv','-movflags','+write_colr',str(temp)],stdin=sp.PIPE)
 dec=sp.Popen([ff,'-v','error','-threads','3','-i',str(src),'-an',*raw,'-'],stdout=sp.PIPE)
 count=0
 try:
  for k in range(spans):
   n=start+k;buf=dec.stdout.read(3110400)
   if len(buf)!=3110400:raise ValueError((i,k,len(buf)))
   if applicable(n):
    f=W/name/'ink-final'/('%04d'%n);meta=json.loads(f.with_suffix('.json').read_text());diff=meta['diff']
    if diff:
     im=cv2.imdecode(np.fromfile(f.with_suffix('.png'),np.uint8),cv2.IMREAD_COLOR)[:,:,::-1];hh,ww=im.shape[:2];hh//=2
     x=meta['offset']+diff['x'];y=diff['y'];ww=min(ww,1920-x);height=min(hh,1080-y)
     if ww>0 and height>0:
      arr=np.frombuffer(bytearray(buf),np.uint8)
      apply(arr,im[:height,:ww],im[hh:hh+height,:ww],x,y);buf=arr;count+=1
   enc.stdin.write(buf)
  if dec.stdout.read(1):raise ValueError((i,'extra frames'))
  enc.stdin.close();dec.stdout.close()
  if dec.wait() or enc.wait():raise RuntimeError(i)
  preserve_icc(src,temp)
  os.replace(temp,dst);print(i,spans,count,dst.name,flush=True)
 finally:
  if enc.poll() is None:enc.kill()
  if dec.poll() is None:dec.kill()
with ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(encode,plan))
