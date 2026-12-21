from pathlib import Path
from contextlib import ExitStack,contextmanager
import json,os,subprocess as sp,sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np
w=Path(__file__).resolve().parent;root=w.parents[1];prev=w.parent/'chapter-seven-si-quad'
sys.path.insert(0,str(w.parent/'film-parameter-overlay'))
from make import line_image,ff
name='第七节_偏心翻转门_角滞留与出射旋转'
N=1125;expand=136;f0=25;f1=98;size=(1920,1080);white=(255,255,255);orange=(255,157,57)
def ease(x):
 u=min(max(x,0.),1.);return u**3*(10+u*(-15+6*u))
def layout(k):
 z=ease(k/(expand-1));return round(960*(1+z)),round(540*(1+z))
def blend(k):return ease((k-f0)/(f1-f0))
def positions(a,b):return [(1920-2*a,0),(1920-a,0),(1920-2*a,b),(1920-a,b)]
def tiled(ims,k,alpha=False):
 a,b=layout(k);out=Image.new('RGBA' if alpha else 'RGB',size);coords=positions(a,b)
 for im,(x,y) in zip(ims,coords):
  if im is None or x+a<=0 or y>=1080:continue
  tile=im if im.size==(a,b) else im.resize((a,b),Image.Resampling.BICUBIC)
  out.paste(tile,(x,y))
 if not alpha and k<expand-1:
  d=ImageDraw.Draw(out)
  d.rectangle((1920-a-1,0,1920-a,1079),fill=(224,224,224));d.rectangle((0,b-1,1919,b),fill=(224,224,224))
 return out
@contextmanager
def read_frames(path,wh):
 cmd=[ff,'-v','error','-threads','2','-i',path,'-an','-vf','scale=in_color_matrix=bt709:out_range=pc','-pix_fmt','rgb24','-f','rawvideo','-threads','1','pipe:1']
 p=sp.Popen(cmd,stdout=sp.PIPE)
 def read():
  data=p.stdout.read(wh[0]*wh[1]*3)
  if len(data)!=wh[0]*wh[1]*3:raise RuntimeError('素材读取中断 '+str(path))
  return Image.frombytes('RGB',wh,data)
 try:yield read
 finally:
  if p.poll() is None:p.terminate()
  p.stdout.close();p.wait()
def pipe_encode(path,images,alpha=False):
 args=['-vf',f'tpad=stop_mode=clone:stop={N-expand}','-frames:v',str(N),'-c:v','qtrle','-threads','2','-pix_fmt','argb'] if alpha else ['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-crf','0','-preset','ultrafast','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-pix_fmt','yuv420p','-threads','4']
 p=sp.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgba' if alpha else 'rgb24','-s','1920x1080','-r','60','-i','-','-an',*args,path],stdin=sp.PIPE)
 try:
  for im in images:p.stdin.write(im.tobytes())
 finally:
  p.stdin.close()
  if p.wait():raise RuntimeError(path)
def start_frames():
 with ExitStack() as stack:
  def reader(tag,sz):return stack.enter_context(read_frames(w/(tag+'.mp4'),sz))
  s0,old,s2,s3=[reader(tag,sz) for tag,sz in [('tail-soft-exit',(960,540)),('tail-soft-entry',size),('tail-hard-exit',(960,540)),('tail-hard-entry',(960,540))]]
  new=reader('edge',size)
  for k in range(expand):
   active=old() if k<=f1 else None
   if k>=f0:
    fresh=new();active=fresh if active is None else Image.blend(active,fresh,blend(k))
   yield tiled([s0(),active,s2(),s3()],k)
def intro():
 target=w/'expand-lossless.mp4';stage=w/'expand-stage.mp4';pipe_encode(stage,start_frames());os.replace(stage,target)
def video():
 join=w/'expand-lossless.mp4'
 if not join.exists():intro()
 sp.run([ff,'-y','-v','error','-i',join,'-i',w/'edge.mp4','-i',w/'pull.mp4','-i',w/'seam.mp4','-filter_complex',f'[1:v]trim=start_frame={expand-f0}:end_frame={414-f0},setpts=PTS-STARTPTS[b];[1:v]trim=start_frame={423-f0}:end_frame={536-f0},setpts=PTS-STARTPTS[c];[1:v]trim=start_frame={970-f0},setpts=PTS-STARTPTS[d];[0:v][b][3:v][c][2:v][d]concat=n=6:v=1:a=0,setsar=1[v]','-map','[v]','-an','-r','60','-c:v','libx264','-crf','15','-preset','fast','-threads','6','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',w/(name+'.mp4')],check=True)
def labels(hot):
 meta=json.loads((root/'examples/extended-results/rel_flip_edge_far.metadata.json').read_text());g=meta['geometry'];law=meta['sourceConfig']['parameters']['params']
 groups=[[('光速：1 m/s',1),('相机四速：跟随实际位移',0),('频移：开',0),('光路：零测地线',0)],[(f"门对：R={meta['sourceConfig']['geometry']['R']:g} m",0),(f"a={meta['a']:g} m  h≈{meta['h']:.3f} m",0)],[('方块：连续介质',1),(f"剪切模量 μ：{law['mu']:g} ρ₀c²",1),(f"弛豫支路模量 μᵥ：{law['muv']:g} ρ₀c²",1),(f"弛豫时间 τ：{law['relax']:g} s",0)],[(f"B 门绕距门心 {g['radius']:g} m 的轴翻转",1),(f"ω ≈ {g['omega']:g} rad/s",1)]]
 hud=Image.new('RGBA',size);y=165
 for group in groups:
  for label,changed in group:
   col=tuple(round(a+(b-a)*hot*changed) for a,b in zip(white,orange))
   hud.alpha_composite(line_image(label,col),(13,y));y+=32
  y+=8
 hud.alpha_composite(line_image('等效应力 / (ρ₀c²)',white),(45,23))
 d=ImageDraw.Draw(hud);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20);d.rectangle((48,63,293,78),fill='white',outline='black')
 for j in range(243):
  rgb=np.clip(1.5-np.abs(4*j/242-np.array([3,2,1])),0,1);d.line((49+j,64,49+j,75),fill=tuple(np.rint(255*rgb).astype(int)))
 for frac in (0,.5,1):
  d.text((49+243*frac,78),f"{frac*meta['maxStress']:.4f}" if frac else '0',font=font,fill='white',stroke_width=2,stroke_fill='black',anchor='mt')
 return hud
def hud_frames():
 src=Image.open(prev/'quad-hud.png').convert('RGBA')
 old=[src.crop((x,y,x+960,y+540)) for x,y in [(0,0),(960,0),(0,540),(960,540)]]
 oldfull=old[1].resize(size,Image.Resampling.BICUBIC)
 cold,hot=labels(0),labels(1)
 for k in range(expand):
  if k==0:yield src;continue
  if k<f0:active=old[1]
  else:
   heat=ease((k-40)/20)*(1-ease((k-f1)/30))
   new=Image.blend(cold,hot,heat) if heat else cold
   # Interpolate premultiplied alpha to preserve fine white strokes.
   if k<51:
    active=oldfull.copy();active.putalpha(active.getchannel('A').point(lambda a:round(a*(1-ease((k-f0)/(51-f0))))))
   elif k<77:
    active=new.copy();active.putalpha(active.getchannel('A').point(lambda a:round(a*ease((k-51)/26))))
   else:active=new
  yield tiled([old[0],active,old[2],old[3]],k,True)
def hud():pipe_encode(w/(name+'_场景参数.mov'),hud_frames(),True)
def deliver():
 edits=[]
 for i,ext in enumerate(('.mp4','_场景参数.mov')):
  path=w/(name+ext);stream=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-show_streams','-of','json',path]))['streams'][0]
  assert (stream['width'],stream['height'],stream['avg_frame_rate'],int(stream['nb_frames']))==(1920,1080,'60/1',N)
  if i:assert stream['pix_fmt']=='argb'
  dest=root/'剪辑/视频'/path.name
  if not dest.exists():os.link(path,dest)
  assert os.path.samefile(path,dest);edits.append([i,114931,116056,dest.name])
 (w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
if __name__=='__main__':
 for key in sys.argv[1:]:{'intro':intro,'video':video,'hud':hud,'deliver':deliver}[key]()
