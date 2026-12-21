from pathlib import Path
from copy import deepcopy
import json, os, shutil
import numpy as np

w=Path(__file__).resolve().parent
root=w.parents[1]
old=root/'elastic-view/newmetric-09_dust_rel_flip_overview'
cap=w/'capture'
cap.mkdir(exist_ok=True)
read=lambda file:json.loads(file.read_text(encoding='utf8'))
def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
config=read(old/'render.json')
frames=read(old/'frames.json')
assert len(frames)==600
for name in {'solid.frag'}|{r['file'] for r in config['textures']+config['cutTextures']+frames[0]['textures']}:
    if not (cap/name).exists():os.link(old/name,cap/name)
config['uniforms']['uFogDistance']['args']=[0]
write(cap/'render.json',config)
out=[]
for i in range(503):
    j,frac=divmod(i*599,502)
    a=frac/502
    lo,hi=frames[j],frames[min(j+1,599)]
    f=deepcopy(lo)
    for key in ['uCenters[0]','uClocks[0]','uProperRanges[0]','uEpochSeconds']:
        x=np.array(lo['uniforms'][key]['args'])
        y=np.array(hi['uniforms'][key]['args'])
        f['uniforms'][key]['args']=(x+a*(y-x)).tolist()
    f['uniforms']['uFogDistance']['args']=[0]
    solid,part=divmod(i*599,1004)
    f['uniforms']['uSolidFrame']['args']=[285+solid]
    f['uniforms']['uSolidTime']['args'][0][2]=part/(60*502)
    f['camera']['properTime']=f['camera']['coordinateTime']=f['uniforms']['uEpochSeconds']['args'][0]
    def texture(frame):
        return next(t for t in frame['textures'] if t['unit']==0)
    def array(frame):
        return np.fromfile(old/texture(frame)['file'],np.float32).astype(float)
    x=array(lo)
    name=f't{i:04}.bin'
    (x+a*(array(hi)-x)).astype(np.float32).tofile(cap/name)
    if i and j==0:f['textures']=[texture(f)]
    texture(f)['file']=name
    out.append(f)
assert out[-1]['uniforms']['uSolidFrame']==frames[-1]['uniforms']['uSolidFrame']
write(cap/'frames.json',out)
even=w.parent/'chapter-seven-dust-even'
html=(even/'roll.html').read_text(encoding='utf8')
def sub(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
html=sub(html,'for(let k=0;k<446;k++)','for(let k=0;k<949;k++)')
html=sub(html,'if(k===445)break;', 'if(k===948)break;')
html=sub(html,'const dt=tau(sourceAt(k+1))-tau(sourceAt(k));','const dt=k>=445?.037*162/445:tau(sourceAt(k+1))-tau(sourceAt(k));')
html=sub(html,'const samples=hq?[[-.25,-.25],[.25,.25]]:[[0,0]];', '''const reduced=k>=490&&k<895;
    const rw=reduced?width/2:width,rh=rw*9/16;
    if(view.size[0]!==rw){studioExportSize=[rw,rh];resize();view.rect=[0,0,rw,rh];view.size=[rw,rh];}
    const samples=hq&&!reduced?[[-.25,-.25],[.25,.25]]:[[0,0]];''')
html=sub(html,'ctx.drawImage(canvas,0,0);}', 'ctx.drawImage(canvas,0,0,width,height);}')
(w/'back.html').write_text(html,encoding='utf8')
shutil.copyfile(even/'roll.json',w/'roll.json')
js=(even/'render.cjs').read_text(encoding='utf8').replace('18735/tmp/chapter-seven-dust-even/','18736/tmp/chapter-seven-dust-overview/')
(w/'render.cjs').write_text(js,encoding='utf8')
