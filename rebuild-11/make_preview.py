from pathlib import Path
import json,base64,subprocess
import numpy as np,h5py
from PIL import Image,ImageDraw,ImageFont
O=Path(__file__).resolve().parent
names=['rel_center','soft_center','hard_center','rel_roll','si_soft_roll','si_hard_roll','rel_flip_edge_far','dust_rel_flip','dust_si_flip','dust_rel_roll','dust_si_roll']
titles=['翻转 · 相对论弹性体','翻转 · SI 软材料','翻转 · SI 硬材料','滚转 · 相对论弹性体','滚转 · SI 软材料','滚转 · SI 硬材料','偏心翻转 · 相对论弹性体','翻转 · 相对论尘埃','翻转 · SI 尘埃','滚转 · 相对论尘埃','滚转 · SI 尘埃']
edges=[]
for z in range(5):
 for y in range(5):
  for x in range(5):
   i=x+5*(y+5*z)
   for axis,step in [(0,1),(1,5),(2,25)]:
    if [x,y,z][axis]<4:edges.append([i,i+step])
E=np.array(edges);data=[];raw=[]
for name,title in zip(names,titles):
 with h5py.File(O/'results'/name/'simulation.h5') as f:
  ts=f['t'][:][::3];q=f['q'][::3].reshape(-1,9,9,9,3)[:,::2,::2,::2].reshape(-1,125,3).astype('<f4')
  assert np.isfinite(q).all()
 raw.append((ts,q));data.append(dict(id=name,title=title,t=ts.tolist(),shape=list(q.shape),q=base64.b64encode(q.tobytes()).decode(),method='4 阶小应变模态' if 'hard' in name else '尘埃世界线' if 'dust' in name else '8³ 非线性有限元'))
template=(O/'preview-template.html').read_text(encoding='utf8');(O/'preview.html').write_text(template.replace('__DATA__',json.dumps(dict(scenes=data,edges=edges),ensure_ascii=False,separators=(',',':'))),encoding='utf8')
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17);small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',13)
def sample(ts,q,t):
 k=np.clip(np.searchsorted(ts,t)-1,0,len(ts)-2);u=np.clip((t-ts[k])/(ts[k+1]-ts[k]),0,1);return q[k]*(1-u)+q[k+1]*u
def frame(t):
 im=Image.new('RGB',(960,880),'#0c1421');d=ImageDraw.Draw(im);d.text((20,10),'新度规 · 11 个场景低分辨率预览',font=font,fill='#eef5ff');d.text((20,38),f'统一门时间 τ = {t:+.2f} s   |   a = 0.3, h = 0.6/π   |   形状预览，非光线追踪',font=small,fill='#a3b6cf')
 for j,((ts,qs),title) in enumerate(zip(raw,titles)):
  ox=j%3*320;oy=68+j//3*200;q=sample(ts,qs,t);C=q.mean(axis=0);r=q-C
  def proj(a):return np.column_stack([ox+160+95*(.86*a[:,0]+.5*a[:,1]),oy+112+95*(.25*a[:,0]-.43*a[:,1]-.86*a[:,2])])
  d.rounded_rectangle((ox+6,oy+3,ox+314,oy+196),8,fill='#142137',outline='#23354d');d.text((ox+17,oy+12),f'{j+1:02}  {title}',font=font,fill='#eff5ff')
  for s in [-.3,.3]:
   if abs(s-C[2])<1:
    plane=np.array([[-.8,-.8,s-C[2]],[.8,-.8,s-C[2]],[.8,.8,s-C[2]],[-.8,.8,s-C[2]],[-.8,-.8,s-C[2]]]);d.line([tuple(p) for p in proj(plane)],fill='#475164',width=1)
  xy=proj(r)
  for a,b in edges:
   s=(q[a,2]+q[b,2])/2;color='#64d9c2' if s<-.3 else '#efbb68' if s<.3 else '#80b7f4';d.line([tuple(xy[a]),tuple(xy[b])],fill=color,width=1)
  d.text((ox+17,oy+174),'入口外 → 门内 → 出口外；视角跟随物体',font=small,fill='#91a7c2')
 d.text((660,708),'蓝：入口外\n黄：门内\n绿：出口外\n\n完整时段与旋转视角见 preview.html',font=small,fill='#a3b6cf',spacing=7)
 return im
frame(1).save(O/'preview.png')
ff=next(Path('C:/Users/bcy00/AppData/Local/Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
p=subprocess.Popen([str(ff),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x880','-r','60','-i','-','-an','-c:v','libx264','-preset','fast','-crf','21','-pix_fmt','yuv420p','-movflags','+faststart',str(O/'preview.mp4')],stdin=subprocess.PIPE)
for k in range(720):p.stdin.write(frame(-2+k/60).tobytes())
p.stdin.close();assert p.wait()==0
print('Created preview.html, preview.png, preview.mp4; 11 scenes, 60 fps, 12 seconds.')
