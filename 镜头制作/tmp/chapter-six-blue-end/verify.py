from pathlib import Path
import gzip,json,sys,xml.etree.ElementTree as E
from PIL import Image,ImageDraw
import numpy as np
w=Path(__file__).resolve().parent;parent=w.parent/'chapter-six-intuition';sys.path.insert(0,str(parent));from captions import captions
src=(parent/'verify.py').read_text('utf8');ns=dict(gzip=gzip,E=E);exec(src[src.index('def track_rows'):src.index('def rgb(')],ns)
p=w.parents[1]/'剪辑/传送门.prproj';rows=ns['track_rows'](p);backup=w/'before.prproj'
start,end,T=106028,107400,4233600000
for tr in [0,1]:rows.remove(('传送门','VideoClipTrack',str(tr),'ClipItems',start*T,end*T))
assert rows==ns['track_rows'](backup);caps=captions(p);assert caps==captions(backup)
assert [(a,b) for a,b,t in caps if start<=a<end]==[(106028,106306),(106306,106688),(106688,107097),(107097,107400)]
sys.path.insert(0,str(w))
from encode import readouts,route
def load(k):return Image.open(w/'program'/f'pr-{start+k}.png').convert('RGB')
def small(im,h1,h2):return np.asarray(im.convert("RGB").crop((0,h1,1920,h2)).resize((480,(h2-h1)//4)),dtype=float)
def err(a,b):return np.mean(abs(a-b))
def tc(f):return f'00:{f//3600:02}:{f//60%60:02}:{f%60:02}'
ks=[0,170,275,419,420,620,900,1100,1240,1305,1315,1316,1317,1371]
scene=[];hud=[]
for k in ks:
    got=load(k);raw=Image.open(w/'final-frames'/f'f{k:04}.jpg').convert('RGBA');assert got.size==raw.size==(1920,1080)
    scene.append(err(small(got,216,900),small(raw,216,900)))
    # Premiere blends the two track layers in linear light, using the BT.1886 display transfer.
    bg=np.asarray(raw.convert('RGB').crop((0,0,1920,212)),float)/255
    ov=np.asarray(readouts(k),float)/255
    simulated=255*((1-ov[:,:,3:])*bg**2.4+ov[:,:,3:]*ov[:,:,:3]**2.4)**(1/2.4)
    hud.append(err(np.asarray(got.crop((0,0,1920,212)),float),simulated))
assert max(scene)<6 and max(hud)<10,(scene,hud)
assert err(small(load(-1),216,900),small(load(0),216,900))<4
before=small(load(1316),218,890);after=small(load(1317),218,890)
assert (before.max(2)>120).mean()>.10 and after.max()<4
sheet=Image.new('RGB',(2*640,4*386),'#191c1f');d=ImageDraw.Draw(sheet)
for i,k in enumerate([0,275,420,620,1100,1305,1316,1317]):
    x=i%2*640;y=i//2*386;sheet.paste(load(k).resize((640,360),Image.Resampling.LANCZOS),(x,y));d.text((x+7,y+365),tc(start+k))
sheet.save(w/'B门侧视与终点_PR实帧.jpg',quality=94)
print('Four original captions. Track edit and output verified.',tc(start),tc(start+1317),tc(end),'discrepancies',max(scene),max(hud),'finite bright coverage',round((before.max(2)>120).mean(),3))


