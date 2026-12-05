from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2,sys,subprocess,os,numpy as np,json
from imageio_ffmpeg import get_ffmpeg_exe
d=Path('tmp/gate-dimensions');src=d/'master.mp4'
starts=[17849,18225,18614,18898,19215,19506]
dest=Path('剪辑/视频/绿板署名')
names=['第二节_对照入口半径R','第二节_门缘半厚度a_近景','第二节_两层间隔的一半h','第二节_纸面连接圆半径h','第二节_穿门固有长度πh']
out=[dest/(n+'.mp4') for n in names]
def fmt(c):return [round(c.get(i)) for i in (3,4,5,7)]
def at(c,k):
 c.set(1,k);ok,im=c.read();assert ok,k;return cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA).astype('float32')
def encode(i):
 a,b=starts[i]-starts[0],starts[i+1]-starts[0]
 movie=src if i==0 else d/'side.mp4'
 if i:a-=376;b-=376
 p=d/(names[i]+'.mp4')
 subprocess.run([get_ffmpeg_exe(),'-loglevel','error','-y','-ss',f'{a/60:.9f}','-i',str(movie),'-frames:v',str(b-a),'-an','-c:v','libx264','-threads','4','-crf','14','-preset','veryfast','-color_range','tv','-color_trc','bt709','-colorspace','bt709','-color_primaries','bt709','-movflags','+faststart',str(p)],check=True)
 v=cv2.VideoCapture(str(p));master=cv2.VideoCapture(str(movie))
 assert fmt(v)==[1920,1080,60,b-a],fmt(v)
 for k in [0,(b-a)//2,b-a-1]:
  old,new=at(master,a+k),at(v,k);assert abs(old-new).mean()<1,(i,k)
 v.release();master.release();assert not out[i].exists();p.rename(out[i])
def stage():
 cap=cv2.VideoCapture(str(src));assert fmt(cap)==[1920,1080,60,1657];cap.release()
 with ThreadPoolExecutor(max_workers=2) as ex:list(ex.map(encode,range(5)))
 print('clips',list(zip(names,np.diff(starts))))
def compare():
 def rows(file):return json.loads((d/file).read_text('utf-8-sig').splitlines()[0])['value']['#value'].split(' / ')[4].splitlines()
 before,after=rows('before.txt'),rows('after.txt');old=[r for r in before if r.startswith('0|17849|')];assert len(old)==1
 expected=set(before)-set(old)
 for i,p in enumerate(out):
  a,b=starts[i:i+2];expected.add(f'0|{a}|{b}|0|{b-a}|1|{p.resolve()}')
 assert expected==set(after) and len(after)==len(before)+4
 exec(Path('tmp/chapter-two/check-captions.py').read_text('utf-8-sig').replace('tmp/chapter-two','tmp/gate-dimensions'),{})
def proof():
 shots=[18160,18532,18820,19115,19430];pics=[]
 for f in shots:
  i=sum(f>=t for t in starts)-1;c=cv2.VideoCapture(str(out[i]));v=at(c,f-starts[i]);c.release()
  im=cv2.imdecode(np.fromfile(str(d/f'pr{f}.png'),np.uint8),1)
  small=cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA)
  corr=np.corrcoef(small[:228].ravel(),v[:228].ravel())[0,1];assert corr>.98,(f,corr)
  pics.append(small)
 cv2.imencode('.jpg',np.vstack([np.hstack(pics[:2]),np.hstack(pics[-2:])]),[1,94])[1].tofile(str(d/'尺寸标注_PR实帧.jpg'))
 im=cv2.imdecode(np.fromfile(str(d/'pr18532.png'),np.uint8),1);cv2.imencode('.jpg',cv2.resize(im,(960,540),interpolation=cv2.INTER_AREA),[1,95])[1].tofile(str(d/'门缘近景_PR实帧.jpg'))
if __name__=='__main__':{'stage':stage,'compare':compare,'proof':proof}[sys.argv[1]]()
