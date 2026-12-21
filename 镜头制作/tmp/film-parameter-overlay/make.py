import os,sys,hashlib,subprocess,re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from itertools import groupby
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import cv2,numpy as np
from fontTools.pens.basePen import BasePen
from fontTools.svgLib.path import parse_path
from plan import *
from glyphs import font_runs
cv2.setNumThreads(1)
out=p.parents[1]/'剪辑/视频/v3.3场景参数'
out.mkdir(exist_ok=True)
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',224)
orange=(255,157,57)
@lru_cache(maxsize=2600)
def line_image(line,col):
 runs=font_runs(line,font)
 width=math.ceil(sum(face.getlength(s) for s,face in runs)/10)+12
 hi=Image.new('RGBA',(width*10,380))
 pen=ImageDraw.Draw(hi)
 x=30
 for s,face in runs:
  pen.text((x,251),s,fill=col,font=face,anchor='ls',stroke_fill='black',stroke_width=20)
  x+=face.getlength(s)
 return hi.resize((width,38),Image.Resampling.LANCZOS)
class Curves(BasePen):
 def __init__(self):super().__init__(None);self.polys=[]
 def _moveTo(self,p):self.polys.append([p])
 def _lineTo(self,p):self.polys[-1].append(p)
 def _qCurveToOne(self,b,c):
  a=np.asarray(self.polys[-1][-1]);b=np.asarray(b);c=np.asarray(c)
  self.polys[-1].extend([(1-t)**2*a+2*t*(1-t)*b+t*t*c for t in np.arange(1,65)/64])
 def _curveToOne(self,b,c,d):
  a=np.asarray(self.polys[-1][-1]);b=np.asarray(b);c=np.asarray(c);d=np.asarray(d)
  self.polys[-1].extend([(1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d for t in np.arange(1,65)/64])
 def _closePath(self):pass
scene=(w/'chapter-six-question-orbit/scene.html').read_text('utf8')
cfg=json.JSONDecoder().raw_decode(scene[scene.index('const config = {"path":')+len('const config = '):])[0]
pen=Curves();parse_path(cfg['path'],pen);glyph=[np.array(poly) for poly in pen.polys]
def layout(i):
 if i==113:return (0,0,1920,1080)
 if i in (120,121):return (0,0,600,1080)
 if i in (126,240,251):return (0,156,1560,460)
 return (0,156,600,460)
def spin(im,k):
 u=min(1,k/(60*.88));t=u*u*(3-2*u);ang=(math.tau*2+math.pi/2)*t
 s=1-(1-u)**2.1;scale=1-s+.448*s
 cx=(1-s)*959.5+s*max(1080*.448/2+12,(77+244)/2*2.8-48)
 cy=(1-s)*539.5+s*min(1080-((1920-1)*.448/2+12),(119+387)/2*2.8-27)
 co,si=math.cos(ang)*scale,math.sin(ang)*scale
 mat=np.float32([[co,-si,cx-co*959.5+si*539.5],[si,co,cy-si*959.5-co*539.5]])
 tile=cv2.warpAffine(np.asarray(im),mat,(1920,1080))
 if k>=218:tile[:,:,3]=np.rint(tile[:,:,3]*min(1,(251-k)/33.6)).astype('uint8')
 return Image.fromarray(tile)
def pixels(view,box):
 x0,y0,ww,hh=box
 im=Image.new('RGBA',(ww,hh))
 for _,x,y,lo,hi,opacity,mask,lines in view:
  panel=Image.new('RGBA',(ww,hh)) if len(view)>1 else im
  for key,dy,line,level in lines:
   col=tuple(round(255+(v-255)*level/15) for v in orange)
   tile=line_image(line,col)
   xx=13+x;yy=165+y+dy
   left=max(0,lo-xx,x0-xx);right=min(tile.width,hi-xx,x0+ww-xx)
   if left<right:panel.alpha_composite(tile.crop((left,0,right,tile.height)),(xx+left-x0,yy-y0))
  if opacity<255:panel.putalpha(panel.getchannel('A').point(lambda s:round(s*opacity/255)))
  if mask:
   typ,k=mask
   if typ=='question':
    s=ease(k,128,282);z=(.92+.08*ease(k,0,28))*78**s
    shift=np.array([960-z*cfg['focus'][0]*s-x0,496+44*s-z*cfg['focus'][1]*s-y0])
    m=np.zeros((hh,ww),np.uint8)
    cv2.fillPoly(m,[np.rint((g*z+shift)*16).astype(np.int32) for g in glyph],255,cv2.LINE_AA,4)
    panel.putalpha(Image.fromarray(((np.asarray(panel.getchannel('A'),dtype='uint16')*m+127)//255).astype('uint8')))
   elif typ=='spin':panel=spin(panel,k)
  if len(view)>1:im.alpha_composite(panel)
  else:im=panel
 return im
def all_runs():
 last={};changes={};prev=-2;span=[]
 for i,c in enumerate(clips):
  batch=[]
  for k in range(c['b']-c['a']):
   n=c['a']+k;views=[];current={}
   for name,x,y,lo,hi,op,mask,rows in state(i,k):
    colored=[]
    for key,dy,line in rows:
     ident=(name,key);current[ident]=line
     if prev==n-1 and ident in last and line!=last[ident]:changes[ident]=n
     age=n-changes.get(ident,-1000);level=15 if age<21 else max(0,35-age)
     colored.append((key,dy,line,level))
    views.append((name,x,y,lo,hi,op,mask,tuple(colored)))
   batch.append(tuple(views))
   for old in last.keys()-current.keys():changes.pop(old,None)
   last=current;prev=n
  # Split where the overlay is absent, so a soft-focus background has no active item.
  offset=0
  for visible,group in groupby(batch,bool):
   seq=list(group);n=len(seq)
   if visible:span.append((i,c['a']+offset,seq,layout(i)))
   offset+=n
 return span
def encode(job):
 i,start,states,box=job
 sig=hashlib.sha256(repr(('22.4px-cmap',box,states)).encode()).hexdigest()[:8]
 dst=out/f'{start:06d}_{clips[i]["name"].split(".")[0][:29]}_场景参数_{sig}.mov'
 x,y,width,height=box
 info=dict(i=i,a=start,b=start+len(states),box=box,path=str(dst))
 if dst.is_file():return info
 scratch=dst.with_suffix('.inprogress.mov')
 args=[str(ff),'-v','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size',f'{width}x{height}','-framerate','60','-i','pipe:0','-an','-vf','setsar=1','-c:v','qtrle','-pix_fmt','argb','-threads','1','-video_track_timescale','60000','-movflags','+faststart',str(scratch)]
 with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
  for view,group in groupby(states):
   n=sum(1 for _ in group);b=pixels(view,box).tobytes()
   if len(states)==1:n=3  # Premiere needs a multi-frame movie; trim its master out point at placement.
   chunk=max(1,min(20,2097152//len(b)))
   for j in range(0,n,chunk):proc.stdin.write(b*min(chunk,n-j))
  proc.stdin.close()
  if proc.wait():raise RuntimeError(str(dst))
 os.replace(scratch,dst)
 print(i,start,len(states),dst.stat().st_size,flush=True)
 return info
if __name__=='__main__':
 jobs=all_runs()
 if len(sys.argv)>1:jobs=[j for j in jobs if j[0] in set(map(int,sys.argv[1:]))]
 with ThreadPoolExecutor(4) as pool:result=list(pool.map(encode,jobs))
 if len(sys.argv)==1:(p/'manifest.json').write_text(json.dumps(result,ensure_ascii=False),'utf8')
 print(len(jobs),'segments',sum(len(z[2]) for z in jobs),'frames',flush=True)

