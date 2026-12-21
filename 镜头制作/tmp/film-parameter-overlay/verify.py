import gzip,xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,os,json
import numpy as np
from list import clips,p,data
manifest=json.loads((p/'manifest.json').read_text('utf8'))
now=json.loads((p/'delivered.json').read_text('utf-8-sig'))
orig=data['list']
others=[dict(r,v=r['v']-(r['v']>1)) for r in now['list'] if r['v']!=1]
assert others==orig,[(a['a'],a['name']) for a,b in zip(others,orig) if a!=b][:10]
added=[r for r in now['list'] if r['v']==1]
assert [(r['a'],r['b'],os.path.normpath(r['path'])) for r in added]==[(r['a'],r['b'],os.path.normpath(r['path'])) for r in manifest]
sys.path.insert(0,str(p.parent/'chapter-six-intuition'))
from captions import captions
proj=p.parents[1]/'剪辑/传送门.prproj'
caps=captions(proj)
assert caps==captions(p/'before.prproj')
def audio_rows(f):
 import xml.etree.ElementTree as E
 r=E.fromstring(gzip.decompress(f.read_bytes()));by={a.get('ObjectID'):a for a in r if a.get('ObjectID')}
 return [[(item.tag,[(key,item.findtext('.//'+key)) for key in ('Start','End','InPoint','OutPoint')]) for link in tr.findall('.//ClipItems/TrackItems/TrackItem') for item in [by[link.get('ObjectRef')]]] for tr in r.findall('AudioClipTrack')]
assert audio_rows(proj)==audio_rows(p/'before.prproj')
stats=[];imgs=[]
for f in sorted(p.glob('before-*.png')):
 n=int(f.stem.split('-')[1]);after=p/f'after-{n}.png'
 a,b=[np.array(Image.open(path).convert('RGB')).astype('int16') for path in [f,after]]
 d=np.max(abs(a-b),axis=2)
 active=next((row for row in manifest if row['a']<=n<row['b']),None)
 if active:
  x,y,w,h=active['box']
  outside=d.copy();outside[max(0,y-2):y+h+2,max(0,x-2):x+w+2]=0
  assert outside.max()<4,(n,outside.max())
 else:assert d.max()<4,(n,d.max())
 stats.append((n,int((d>18).sum()),active['i'] if active else None))
 if n in [25535,26550,43860,72900,85806,86605,98000,110934]:
  imgs.append((n,Image.fromarray(b.astype('uint8'))))
print('QC',stats)
print('original',len(orig),'new',len(added),'v1 shots',len({x['i'] for x in manifest}),'screened',len(caps),'captions','frames',sum(r['b']-r['a'] for r in manifest))
def tc(n):return f'{n//216000:02d}:{n//3600%60:02d}:{n//60%60:02d}:{n%60:02d}'
imgs.sort(key=lambda z:z[0])
sheet=Image.new('RGB',(1280,((len(imgs)+1)//2)*338),'#1a1c20');pen=ImageDraw.Draw(sheet)
for j,(n,pic) in enumerate(imgs):
 x=j%2*640;y=j//2*338
 small=pic.resize((448,252),Image.Resampling.LANCZOS)
 sheet.paste(small,(x,y+33))
 tile=pic.crop((10,155,306,355))
 sheet.paste(tile.resize((284,192),Image.Resampling.LANCZOS),(x+350,y+140))
 pen.text((x+10,y+6),tc(n),font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',17),fill='white')
sheet.save(p/'全片场景参数_PR实帧.jpg',quality=94)

