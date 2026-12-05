"""Physical camera paths and edit manifest for the eleven requested segments."""
import json,pathlib,math
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'视频输出/滚转与翻转_十一段';OUT.mkdir(exist_ok=True)
ASSETS=ROOT/'examples/extended-results'
SEGMENTS=[('rel_roll','overview'),('rel_roll','split'),('si_soft_roll','split'),('si_hard_roll','split'),('dust_rel_roll','split'),('dust_si_roll','split'),('rel_flip_edge_far','overview'),('rel_flip_edge_far','split'),('dust_rel_flip','overview'),('dust_rel_flip','split'),('dust_si_flip','split')]
shots=[]
for i,(name,kind) in enumerate(SEGMENTS,1):
 for view in (['overview'] if kind=='overview' else ['entry','exit']):
  scene=json.loads((ASSETS/(name+'.scene.json')).read_text(encoding='utf8'))
  meta=json.loads((ASSETS/(name+'.metadata.json')).read_text(encoding='utf8'));g=meta['geometry'];C=meta['c'];roll=g['motion']=='roll';offset=meta.get('offset',0)
  scene['settings'].update(fov=120,rayMode=0,rayMix=0,doppler=True,colorShift=True,timeScale=1,transferEnabled=False,dynamicScale=1,scale=1,budget=1024)
  scene['elasticResult'].update(color=2 if name.startswith('dust') else 1,section=True,axis=1,side=1,cut=0,opacity=.2)
  if name=='si_hard_roll':scene['elasticResult']['asset']='si_hard_roll_slice.psolid.gz'
  camera=dict(mode='free',up=[0,1,0],speed=2.4,acceleration=.7)
  if view=='overview':
   exitx=g['exitX']
   scene['mouths'][0]['center'][0]=exitx
   pos=[(g['entryX']+exitx)/2,4,8.5 if roll else 8.2];forward=[0,-pos[1],-pos[2]];T=6 if roll else 5
   if not roll:
    # Same proper rigid repositioning as the earlier validated panorama:
    # incoming assembly x_new=diag(-1,1,-1)x_old+(-1,0,0).
    pos=[(g['exitX']-1-g['radius'])/2,4,7.2];forward=[0,-4,-6.2];T=3.5
    scene['offlineIncomingIsometry']={'rotation':[-1,1,-1],'translation':[-1,0,0]}
  elif view=='exit':
   pos=[g['exitX']+offset,1.1,6];forward=[0,-.5,-6];T=1.6 if C==1 else -3
   if roll and C==1:pos=[g['exitX']+offset,1.3,8];forward=[0,-1,-8];T=3.6
  elif roll:
   # Comoving observer behind and slightly above the incoming block.
   T=-1;pos=[g['entryX'],.85,2.2];forward=[0,-.25,-1]
   beta=-.5/C;gamma=1/math.sqrt(1-beta*beta)
   camera['U']=[gamma,0,0,gamma*beta]
  else:
   T=-3;pos=[g['entryX']+offset,.85,-1.65];forward=[0,-.2,1]
   if offset:
    # At x=3 this swept ring intersects the old observer. Move inward while
    # preserving a clear view of the offset body; audit the transported path.
    pos=[g['entryX']+.15,.85,-1.65];forward=[.524,-.676,.489]
  camera.update(state={'chart':0,'q':pos},forward=forward,coordinateTime=T*C,properTime=T*C)
  scene['camera']=camera
  shot=f'{i:02}_{name}_{view}';file=OUT/(shot+'.scene.json');file.write_text(json.dumps(scene,ensure_ascii=False,indent=2),encoding='utf8')
  shots.append(dict(id=shot,segment=i,name=name,asset=scene['elasticResult']['asset'],view=view,scene=str(file),capture='extended-'+shot,seconds=10,fps=60))
manifest=dict(width=1920,height=1080,fps=60,duration=110,segments=[dict(index=i,name=n,view=v) for i,(n,v) in enumerate(SEGMENTS,1)],shots=shots)
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
print(OUT)
