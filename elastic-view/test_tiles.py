import json,pathlib,numpy as np,time
P=pathlib.Path(__file__).parent/'capture';d=json.loads((P/'render.json').read_text());u={k:v['args'][0] for k,v in d['uniforms'].items() if not k.endswith('Rest')};n=u['uSolidFineSize'][0];tree=np.fromfile(P/'cut11.bin',np.float32)[:3*n*12].reshape(3,n,12).astype(float);first,dt,phase,gm=u['uSolidTime'];frame=u['uSolidFrame'];tree[:,:,3]=(tree[:,:,3]-first)/dt-frame;tree[:,:,7]=(tree[:,:,7]-first)/dt-frame
heads=np.fromfile(P/'texture14.bin',np.int32).reshape(-1,4);ids=np.fromfile(P/'texture15.bin',np.int32);W,H=u['uResolution'];cols,rows,tile,_=u['uSolidTileSize'];q=np.array(u['uCamQ']);basis=np.array([u['uCamRight'][1:],u['uCamUp'][1:],u['uCamForward'][1:]]);rng=np.random.default_rng(9401);checked=0;refs=0
for ix in range(240):
 x,y=rng.uniform(0,W),rng.uniform(0,H)
 if ix<120:x=rng.uniform(.35,.65)*W;y=rng.uniform(.28,.65)*H
 local=np.array([(2*x-W)/W*u['uTanHalfFov'],(2*y-H)/W*u['uTanHalfFov'],1]);direction=local@basis;direction/=np.linalg.norm(direction);K=np.r_[direction,-(1-u['uRayMix'])*u['uInvC']/dt];X=np.r_[q,phase/dt];h=heads[int(y//tile)*cols+int(x//tile)];candidates=set(ids[h[0]:h[0]+h[1]])
 for chart in range(2):
  node=0
  while node<n:
   a=tree[chart,node];skip=round(a[10]);lo=a[:4];hi=a[4:8];ok=not np.any(lo>hi);enter=0;leave=1e4
   for j in range(4):
    if abs(K[j])<1e-25:ok&=lo[j]<=X[j]<=hi[j]
    else:s=(lo[j]-X[j])/K[j];t=(hi[j]-X[j])/K[j];enter=max(enter,min(s,t));leave=min(leave,max(s,t))
   if not ok or leave<enter:node=skip;continue
   if a[8]>=0:node+=1;continue
   assert any(r//n==chart and r%n<=node<round(tree[chart,r%n,10]) for r in candidates),(x,y,chart,node);refs+=1;node=skip
 checked+=1
report={'raysChecked':checked,'intersectingLeavesCovered':refs,'omittedCandidates':0};print(report);(P.parent/'tile-verification.json').write_text(json.dumps(report,indent=2))
