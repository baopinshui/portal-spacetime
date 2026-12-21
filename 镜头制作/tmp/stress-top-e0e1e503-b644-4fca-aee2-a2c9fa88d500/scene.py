from pathlib import Path
import json, gzip, struct, os, shutil
import numpy as np

base=Path('examples/正中翻转_B左A右')
dest=Path('examples/上下双门_三秒迎面碰撞')
dest.mkdir(exist_ok=True)
scene=json.loads(next(base.glob('*.scene.json')).read_text('utf8'))
src=base/scene['elasticResult']['asset']
name='vertical_y_4x_delay55'
fps=60
duration=3
period=2*np.pi*3/.4
rate=4.
last=179/fps*rate
t0=3.35
delay=5.5
ang=0.
# A emits towards the descending camera. B keeps its measured flip and its
# reference centre sits on the same vertical line as A.
Qa=np.array([[1.,0,0],[0,np.cos(ang),np.sin(ang)],[0,-np.sin(ang),np.cos(ang)]])
Qb=np.eye(3)
centres=np.array([[0.,0.,1.25],[0.,6.6,1.25]])
old_centres=np.array([m['center'] for m in scene['mouths']])
for i,(mouth,Q) in enumerate(zip(scene['mouths'],[Qa,Qb])):
    mouth['center']=centres[i].tolist()
    mouth['velocity']=(Q@mouth['velocity']).tolist()
    mouth['basis']=(np.asarray(mouth['basis'])@Q.T).tolist()
scene['mouths'][0]['clock']=-delay
def header(f):
    assert f.read(8)==b'PSOLID01'
    return json.loads(f.read(struct.unpack('<I',f.read(4))[0]))
asset=dest/(name+'.psolid.gz')
if not asset.exists():
    with gzip.open(src,'rb') as inp,gzip.open(asset.with_suffix('.partial'),'wb',compresslevel=2) as out:
        meta=header(inp);meta['physics']['mouths']=scene['mouths']
        h=json.dumps(meta,separators=(',',':'),ensure_ascii=False).encode();h+=b' '*(-len(h)%4)
        out.write(b'PSOLID01'+struct.pack('<I',len(h))+h)
        for key,spec in sorted(meta['arrays'].items(),key=lambda kv:kv[1]['offset']):
            size=spec['bytes']
            if key not in ('bounds','fineBounds'):
                while size:
                    part=inp.read(min(8*1024**2,size));assert part
                    out.write(part);size-=len(part)
                continue
            box=np.frombuffer(inp.read(size),'<f4').copy().reshape(spec['shape'])
            for ch,Q in enumerate([Qa,Qb]):
                lo=box[ch,...,0,:3].astype('d');hi=box[ch,...,1,:3].astype('d')
                centre=((lo+hi)/2-old_centres[ch])@Q.T+centres[ch]
                half=((hi-lo)/2)@np.abs(Q.T)
                box[ch,...,0,:3]=np.nextafter((centre-half).astype('<f4'),np.float32(-np.inf))
                box[ch,...,1,:3]=np.nextafter((centre+half).astype('<f4'),np.float32(np.inf))
            box[0,...,:2,3]+=delay;out.write(box.tobytes())
    os.replace(asset.with_suffix('.partial'),asset)
lod=dest/(name+'.lod.gz')
if not lod.exists():shutil.copyfile(next(base.glob('*.lod.gz')),lod)
with gzip.open(asset,'rb') as inp:
    meta=header(inp);assert meta['physics']['mouths']==scene['mouths']
    data=inp.tell();dt=meta['dt'];tau=t0+last-delay
    f=(tau-meta['start'])/dt;k=int(np.floor(f));frac=f-k
    count=meta['vertices']
    inp.seek(data+k*count*16);q=np.frombuffer(inp.read(count*32),'<f4').reshape(2,count,4)[:,:,:3]
    spec=meta['arrays']['triangles'];inp.seek(data+spec['offset']);tri=np.frombuffer(inp.read(spec['bytes']),'<i4').reshape(-1,3)
# Intersect the output axis at the time of the last frame with the same
# spacetime tetrahedra used by the material ray intersection.
xyz=q[:,tri,:].transpose(1,0,2,3).reshape(-1,6,3).astype('d')
xyz=xyz[((xyz[:,:,:2].min(1)<=0)&(xyz[:,:,:2].max(1)>=0)).all(1)]
hits=[]
for corners in [[0,1,2,5],[0,1,4,5],[0,3,4,5]]:
    v=xyz[:,corners];P=v.copy();P[:,:,2]=(np.array(corners)>=3).astype(float)
    M=(P[:,1:]-P[:,:1]).transpose(0,2,1);ok=np.abs(np.linalg.det(M))>1e-16
    w=np.linalg.solve(M[ok],(np.array([0,0,frac])-P[ok,0])[:,:,None])[:,:,0];w=np.column_stack([1-w.sum(1),w])
    inside=(w.min(1)>=-1e-10)
    hits.extend(-(v[ok][inside,:,2]*w[inside]).sum(1))
assert hits
normal=Qa[:,2]
end=centres[0]+normal*(max(hits)+meta['a']-np.pi*meta['h']/2)
# Set distance from A as a function of descending height. The camera clears
# B's swept rim, comes over the emitting block, then crosses to its front.


height=9.25
start=centres[0]+np.array([0.,height,3.1])
drop=np.array([0.,height-6.7,height-4.8,height-2.85,height-1.65,height-.55,height])
depth=np.array([3.1,5.15,5.20,4.08,3.67,end[2]-centres[0,2]+.045,end[2]-centres[0,2]])
gradient=np.array([1.25,.23,-.30,-.52,0.,0.,-.10])
def profile(u,deriv=False):
    i=np.clip(np.searchsorted(drop,u,'right')-1,0,len(drop)-2)
    h=drop[i+1]-drop[i];w=(u-drop[i])/h
    a=depth[i];b=depth[i+1];c=h*gradient[i];d=h*gradient[i+1]
    if deriv:return (6*w*(1-w)*(b-a)+(3*w*w-4*w+1)*c+(3*w*w-2*w)*d)/h
    return a+(b-a)*w*w*(3-2*w)+c*w*(1-w)**2+d*w*w*(w-1)
def zprof(u):return profile(u)
def slope(u):return profile(u,True)
grid=np.linspace(0,height,16385)
ds=np.hypot(1.,slope(grid))
length=np.r_[0.,np.cumsum((ds[1:]+ds[:-1])*.5*np.diff(grid))]
speed=length[-1]/last
def position(t):
    u=np.interp(min(t,last)*speed,length,grid)
    pos=centres[0]+[0.,height-u,zprof(u)]
    return pos+max(t-last,0)*velocity(last)
def velocity(t):
    u=np.interp(min(t,last)*speed,length,grid)
    dz=slope(u);return speed*np.array([0.,-1.,dz])/np.hypot(1.,dz)
# Arc-length samples are encoded as native Hermite cubics, with knots also
# placed at each join of the depth profile.
ticks=np.unique(np.r_[np.linspace(0,last,361),np.interp(drop,grid,length)/speed,12.])
path=[]
for i,t in enumerate(ticks):
    p=position(t);v=velocity(t)
    k=dict(t=float(t),position=p.tolist(),ease='linear')
    if i:k['in']=(p-(t-ticks[i-1])*v/3).tolist()
    if i+1<len(ticks):k['out']=(p+(ticks[i+1]-t)*v/3).tolist()
    path.append(k)
# Pitch only lifts. The framing changes from the upper mouth to the lower
# mouth through translation, with one final lift to meet the incoming face.
ori=[dict(t=0.,angles=[0.,-32.,0.],ease='smooth'),
     dict(t=3.8,angles=[0.,-28.,0.],ease='linear'),
     dict(t=last-1.4,angles=[0.,-28.,0.],ease='cubic'),
     dict(t=last,angles=[0.,0.,0.],ease='linear')]
pitch=np.radians(ori[0]['angles'][1])
forward=[0.,np.sin(pitch),-np.cos(pitch)]
scene['elasticResult'].update(asset=asset.name,section=False,lod=True,opacity=1,color=1)
scene['settings'].update(fov=96,timeScale=rate)
scene['camera'].update(mode='static',state={'chart':0,'q':start.tolist()},coordinateTime=t0,properTime=0,forward=forward,up=[0,1,0])
shot=dict(id='上门吞入_下门出射_迎面相撞',kind='physics',duration=duration,timeScale=rate,
          camera=dict(mode='static',chart=0,path=path,orientation=ori,fov=96),diagram={'visible':False})
(dest/'三秒_上下双门.json').write_text(json.dumps(dict(version='portal-studio-1',scene=scene,timeline=dict(fps=fps,width=1920,height=1080,shots=[shot])),ensure_ascii=False,indent=2),encoding='utf8')
print(dict(rate=rate,period=period,last=last,contact=end.tolist(),localFront=max(hits)),flush=True)
