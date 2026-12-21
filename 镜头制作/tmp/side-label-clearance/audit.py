import json,sys,os,subprocess as sp
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
w=Path(__file__).resolve().parent
records=json.loads((w/'live.json').read_text('utf-8-sig'))['list'];m=json.loads((w.parent/'film-parameter-overlay/manifest.json').read_text('utf-8-sig'))
base=[r for r in records if r['v']==0];fg=[r for r in records if r['v']>1 and r['enabled'] and any(a['a']<r['b'] and a['b']>r['a'] for a in m)]
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',13)
def tc(n):return '%02d:%02d:%02d'%(n//3600,n//60%60,n%60)
def frames(c,n):
 p=c['path']
 if p.lower().endswith(('.jpg','.png')):return [np.array(Image.open(p).convert('RGB'))]*len(n)
 cap=cv2.VideoCapture(p,cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1]);num=cap.get(7);fps=cap.get(5);out=[]
 for k in n:
  cap.set(cv2.CAP_PROP_POS_FRAMES,round(min(num-1,(c['ip']+(k-c['a'])*(c['op']-c['ip'])/(c['b']-c['a']))*fps/60)));ok,im=cap.read()
  if not ok:raise Exception((p,k))
  out.append(cv2.cvtColor(im,cv2.COLOR_BGR2RGB))
 cap.release();return out
def render(row):
 i,m0=row;c=base[m0['i']];a,b=m0['a'],m0['b'];ns=[a+min(b-a-1,int(f*(b-a))) for f in [.02,.29,.58,.96]]
 images=frames(c,ns);q=Image.new('RGB',(784,117),'#151515');d=ImageDraw.Draw(q);d.text((1,0),str(m0['i'])+' '+tc(a)+' '+c['name'],font=font,fill='white')
 for j,im in enumerate(images):
  # Show 620x425 crop at native HUD anchor and the whole shot for underlying baked text.
  f=Image.fromarray(im);q.paste(f.crop((0,0,620,470)).resize((132,100)),(j*132,17))
 q.paste(Image.fromarray(images[2]).resize((182,100)),(534,17))
 return q
if __name__=='__main__':
 with ThreadPoolExecutor(5) as pool:
  rows=list(pool.map(render,enumerate(m)))
 for i in range(0,len(rows),18):
  out=Image.new('RGB',(1568,117*((min(18,len(rows)-i)+1)//2)),'#191919')
  for j,r in enumerate(rows[i:i+18]):out.paste(r,(j%2*784,j//2*117))
  out.save(w/('base%03d.jpg'%i),quality=92)
 print(len(rows))
