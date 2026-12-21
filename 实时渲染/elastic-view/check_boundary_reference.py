import pathlib,json,numpy as np,sys
HERE=pathlib.Path(__file__).resolve().parent
ns={'__file__':str(HERE/'test_orbit_hit.py')}
exec((HERE/'test_orbit_hit.py').read_text(encoding='utf8').split('X,K=cases();')[0],ns)
OUT=HERE.parent/'视频输出/双门同框/边界诊断'
INDEX=int(sys.argv[1]) if len(sys.argv)>1 else 420
gpu=np.load(OUT/f'first-hit-{INDEX}.npy');mask=gpu[:,:,0]<1e10
xx=[];yy=[]
for x in range(1060,1385):
 y=np.flatnonzero(mask[:,x])
 if len(y):
  for j in range(max(0,y[-1]-12),min(1080,y[-1]+16)):xx.append(x);yy.append(j)
xx=np.asarray(xx);yy=np.asarray(yy)
u=json.loads((HERE/'video-rel-overview/frames.json').read_text(encoding='utf8'))[INDEX]['uniforms']
arg=lambda k:np.array(u[k]['args'][0])
pixel=np.column_stack([(2*(xx+.5)-1920)/1920,(2*(1080-yy-.5)-1080)/1920])
n=np.column_stack([pixel*arg('uTanHalfFov'),np.ones(len(xx))]);n/=np.linalg.norm(n,axis=1)[:,None]
K=-arg('uCamU')+n[:,0,None]*arg('uCamRight')+n[:,1,None]*arg('uCamUp')+n[:,2,None]*arg('uCamForward')
K/=np.linalg.norm(K[:,1:],axis=1)[:,None]
X=np.tile(np.r_[arg('uCamTime')+arg('uEpochSeconds'),arg('uCamQ')],(len(xx),1))
X[:,1:]=(X[:,1:]-[-1,0,0])*[-1,1,-1];K[:,1:]*=[-1,1,-1]
truth,depth=ns['reference'](X,K)
wrong=(truth<24)!=(gpu[yy,xx,0]<24)
ids=np.flatnonzero(wrong)
print('RAYS',len(xx),'MISMATCH',len(ids),flush=True)
print([(int(xx[i]),int(yy[i]),float(truth[i]),float(gpu[yy[i],xx[i],0]),float(depth[i])) for i in ids[:30]],flush=True)
np.savez(OUT/'edge-reference.npz',xx=xx,yy=yy,X=X,K=K,truth=truth,depth=depth,wrong=wrong)
both=(truth<24)&(gpu[yy,xx,0]<24)
report={'frame':INDEX,'rays':len(xx),'missedOrSpuriousHits':int(wrong.sum()),'maxDistanceError':float(np.max(np.abs(truth[both]-gpu[yy[both],xx[both],0])))}
(OUT/f'reference-{INDEX}.json').write_text(json.dumps(report,indent=2),encoding='utf8')
assert len(ids)==0,report
assert report['maxDistanceError']<.002,report
