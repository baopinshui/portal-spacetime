from pathlib import Path
import re
from fixes import fixh
d=Path('tmp/seam-audit')
data=[
 ('intro','desk-depth',-716,716,'drawProperties'),('props','desk-side',0,2901,'drawProperties'),
 ('hyper','desk-half/lead',0,834,'drawNext'),('fold','desk-develop',0,1124,'drawNext'),
 ('flat','desk-soft-rim',1124,821,'drawNext'),('local','desk-locality',0,963,'drawNext'),
 ('curv','curv-travel',0,163,'drawNext'),('band','desk-halves',80,522,'drawNext')]
for name,path,start,count,fn in data:
 dest=d/name;dest.mkdir(exist_ok=True);b=Path('tmp')/path
 h=(b/'desk.html').read_text(encoding='utf-8-sig');(dest/'desk.html').write_text(fixh(h),encoding='utf8')
 s=(b/'scene.js').read_text(encoding='utf-8-sig');(dest/'scene.js').write_text(s,encoding='utf8')
 # Pin the renderer to each existing shot; use the original script for the untouched lead half.
 if name=='hyper':(dest/'opening.js').write_bytes(Path('tmp/desk-hypercube/scene.js').read_bytes())
 r=Path('tmp/desk-side/render.cjs').read_text(encoding='utf8')
 r=r.replace("'--headless=new'","'--disable-accelerated-2d-canvas','--headless=new'") if name in ['intro','props','hyper'] else r
 if name=='hyper':
  r=r.replace("await ev(fs.readFileSync(path.join(dir,'scene.js'),'utf8'));","await ev(fs.readFileSync(path.join(dir,'opening.js'),'utf8'));")
 a=r.index('const titleData=');z=r.index('const check=',a)
 title=r[a:z].replace('../desk-descend-close/','../../desk-descend-close/') if fn=='drawProperties' else ''
 r=r[:a]+title+r[z:]
 a=r.index('const frames=');bidx=r.index('const end=',a)
 r=r[:a]+f'const frames=Array.from({{length:{count}}},(_,i)=>i+({start}));\n'+r[bidx:]
 r=r.replace("'tail.mp4'","'fixed.mp4'").replace("'drawProperties('+n+",repr(fn+'(')+'+n+')
 if name=='hyper':r=r.replace('for(const n of frames){','for(const n of frames){if(n===500)await ev(fs.readFileSync(path.join(dir,"scene.js"),"utf8"));')
 if name in ['curv','band']:
  a=r.index('const end=');z=r.index('ws.close()',a)
  r=r[:a]+'''for(const n of frames){const value=await ev('drawNext('+n+').toDataURL("image/jpeg",.98).split(",")[1]');fs.writeFileSync(path.join(dir,'f'+n+'.jpg'),Buffer.from(value,'base64'));}
'''+r[z:]
 (dest/'render.cjs').write_text(r,encoding='utf8')
