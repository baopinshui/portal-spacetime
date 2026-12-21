from pathlib import Path
import json,gzip,struct,shutil,os
import numpy as np
root=Path.cwd()
base=root/'examples/正中翻转_B左A右'
dst=root/'examples/向右跟拍_B入A出碰撞';dst.mkdir(exist_ok=True)
s=json.loads(next(base.glob('*.scene.json')).read_text('utf8'))
src=base/s['elasticResult']['asset'];name='rel_tracking_delay15'
delay=15.
with gzip.open(src,'rb') as f:
 assert f.read(8)==b'PSOLID01'
 m=json.loads(f.read(struct.unpack('<I',f.read(4))[0]));start=f.tell();dt=m['dt'];n=m['vertices']
 s['mouths'][0]['clock']=-delay
 m['physics']['mouths']=s['mouths'];head=json.dumps(m,separators=(',',':'),ensure_ascii=False).encode();head+=b' '*(-len(head)%4)
 save=dst/(name+'.psolid.gz')
 if not save.exists():
  with gzip.open(save.with_suffix('.partial'),'wb',compresslevel=2) as out:
   out.write(b'PSOLID01'+struct.pack('<I',len(head))+head)
   for k,a in sorted(m['arrays'].items(),key=lambda x:x[1]['offset']):
    left=a['bytes']
    if k in ['bounds','fineBounds']:
     data=np.frombuffer(f.read(left),'<f4').copy().reshape(a['shape']);data[0,...,:2,3]+=delay;out.write(data.tobytes())
    else:
     while left:
      b=f.read(min(left,8*1024**2));assert b;out.write(b);left-=len(b)
  os.replace(save.with_suffix('.partial'),save)
 f.seek(start);num=round((5.5-m['start'])/dt)+2
 q=np.frombuffer(f.read(num*n*16),'<f4').reshape(num,n,4)
 tri=m['arrays']['triangles'];f.seek(start+tri['offset']);tri=np.frombuffer(f.read(tri['bytes']),'<i4').reshape(-1,3)
lod=dst/(name+'.lod.gz')
if not lod.exists():shutil.copyfile(next(base.glob('*.lod.gz')),lod)
s['elasticResult'].update(asset=save.name,color=1,section=False,opacity=1,lod=True)
A=np.array(s['mouths'][0]['center']);B=np.array(s['mouths'][1]['center'])
# Locate first contact with the recorded, linearly swept surface triangles.
p=np.array([-15.6,.88,4.]);v=np.array([.70,-.041,-.055]);T0=-.5
hits=[]
for i in range(num-1):
 t=m['start']+i*dt+delay-T0
 if t<15 or t>21:continue
 x=q[i:i+2,:,:3]*[1,1,-1]+A
 delta=x-(p+np.array([t,t+dt])[:,None,None]*v)
 if np.any(delta.min((0,1))>0) or np.any(delta.max((0,1))<0):continue
 vertices=delta[:,tri,:].transpose(1,0,2,3).reshape(-1,6,3)
 ids=np.nonzero(((vertices.min(1)<=0)&(vertices.max(1)>=0)).all(1))[0]
 for corners in ([0,1,2,5],[0,1,4,5],[0,3,4,5]):
  if len(ids)==0:continue
  P=vertices[ids][:,corners,:]
  mat=(P[:,1:]-P[:,:1]).transpose(0,2,1)
  ok=abs(np.linalg.det(mat))>1e-16
  if not np.any(ok):continue
  w=np.linalg.solve(mat[ok],-P[ok,0,:,None])[:,:,0];weights=np.column_stack([1-w.sum(1),w]);good=weights.min(1)>=-1e-8
  hits.extend((t+dt*(weights[good]@(np.asarray(corners)>=3))).tolist())
hit=min(hits)
# Last encoded frame lands on first contact. Use a short acceleration at startup.
fps=60;endframe=round(hit*fps);lead=hit-endframe/fps;duration=(endframe+1)/fps;T0+=lead;p=p+lead*v
def state(t):
 k=min(t/.6,1.);return p+v*(.3+t*k-.3*k*k if t<.6 else t),v*k
def pathkey(t):return {'t':t,'position':state(t)[0].tolist(),'ease':'linear'}
keys=[pathkey(t) for t in [0,.6,duration+.01]];keys[0]['out']=keys[0]['position'];keys[1]['in']=(state(.6)[0]-v*.6/3).tolist()
# During ingestion, lag slightly behind and stand farther from the mouth.
# Match the existing velocity at each join and rejoin before first contact.
swallow=7.
rejoin=18.8
wide_position=state(swallow)[0]+[-.75,0,3.2]
keys[1]['out']=(state(.6)[0]+v*(swallow-.6)/3).tolist()
wide_key={'t':swallow,'ease':'linear','position':wide_position.tolist(),
          'in':(wide_position-v*(swallow-.6)/3).tolist(),
          'out':(wide_position+v*(rejoin-swallow)/3).tolist()}
rejoin_key=pathkey(rejoin)
rejoin_key['in']=(state(rejoin)[0]-v*(rejoin-swallow)/3).tolist()
keys[2:2]=[wide_key,rejoin_key]
# One eased pan about the vertical axis, ending exactly on the contact frame.
fov=116
pitch=-6
ori=[{'t':0,'angles':[-36,pitch,0],'ease':'cubic'},
     {'t':endframe/fps,'angles':[-12,pitch,0]}]
yaw,tilt=np.radians(ori[0]['angles'][:2])
forward=[-np.sin(yaw)*np.cos(tilt),np.sin(tilt),-np.cos(yaw)*np.cos(tilt)]
s['camera'].update(mode='static',state={'chart':0,'q':state(0)[0].tolist()},coordinateTime=T0,properTime=0,forward=forward,up=[0,1,0])
s['settings'].update(fov=fov,timeScale=1)
cam=dict(mode='static',chart=0,path=keys,orientation=ori,fov=fov)
shot=dict(id='B入_A出_首次接触',kind='physics',duration=duration,timeScale=1,camera=cam,diagram={'visible':False})
doc={'version':'portal-studio-1','scene':s,'timeline':{'fps':fps,'width':1920,'height':1080,'shots':[shot]}}
(dst/'跟拍_吞入出射与相撞.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf8')
print('first contact:',endframe/60,'coordinate time',T0+endframe/60,'position',state(endframe/60)[0],'duration',duration,flush=True)


