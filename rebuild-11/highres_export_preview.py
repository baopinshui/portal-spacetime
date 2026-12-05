from pathlib import Path
import importlib.util,json,sys
import numpy as np,h5py
from numpy.polynomial.legendre import legvander
O=Path(__file__).resolve().parent;H=O/'highres';dest=H/'preview-data';dest.mkdir(exist_ok=True)
names=['rel_center','soft_center','hard_center','rel_roll','si_soft_roll','si_hard_roll','rel_flip_edge_far','dust_rel_flip','dust_si_flip','dust_rel_roll','dust_si_roll']
axis=np.linspace(-.44,.44,5);z,y,x=np.meshgrid(axis,axis,axis,indexing='ij');A=np.stack([x,y,z],-1).reshape(-1,3)
def save(name,ts,Q):
 d=dest/name;d.mkdir(exist_ok=True)
 assert np.isfinite(Q).all()
 with h5py.File(d/'simulation.h5','w') as f:
  for k,v in dict(t=ts,q=Q,reference=A).items():f.create_dataset(k,data=v,compression='lzf')
 print('PREVIEW',name,flush=True)
for name in names:
 if name in ['rel_center','soft_center','rel_roll','si_soft_roll','rel_flip_edge_far']:
  with h5py.File(H/'production'/name/'simulation.h5') as f:
   assert f.attrs['complete'];ts=f['trajectory/tau'][::6];Q=np.array([f['trajectory/q'][k].reshape(49,49,49,3)[::12,::12,::12].reshape(-1,3) for k in range(0,len(f['trajectory/tau']),6)])
 elif name in ['hard_center','si_hard_roll']:
  roll=name=='si_hard_roll';path=H/('hardroll/results/hard_p16_dt480/simulation.h5' if roll else 'hardflip/results/hard_center_p16_dt240/simulation.h5')
  with h5py.File(path) as f:
   summary=json.loads(f.attrs['summary_json']);assert summary['first_order_elastic_feedback'];step=48 if roll else 24;ts=f['t'][::step];Y=f['rigid_state'][::step]+f['rigid_first_order_correction'][::step];U=f['eigenvectors'][:];S=f['elastic_state'][::step,:,0];disp=np.zeros((len(ts),125,3))
   if roll:
    ids=f['basis_indices'][:];B=[legvander(A[:,d]/.44,16)*np.sqrt(2*np.arange(17)+1) for d in range(3)];value=B[0][:,ids[:,1]]*B[1][:,ids[:,2]]*B[2][:,ids[:,3]]
    for d in range(3):mask=ids[:,0]==d;M=value[:,mask]@U[mask];disp[:,:,d]=S@M.T
    body=A[None,:,:]+disp;c=np.cos(Y[:,2,None]);s=np.sin(Y[:,2,None]);Q=np.stack([-c*body[:,:,0]-s*body[:,:,1],-s*body[:,:,0]+c*body[:,:,1],body[:,:,2]+Y[:,0,None]],-1)
   else:
    Bx=legvander(A[:,0]/.44,16)*np.sqrt(2*np.arange(17)+1);Bz=legvander(A[:,2]/.44,16)*np.sqrt(2*np.arange(17)+1);B=(Bz[:,:,None]*Bx[:,None,:]).reshape(125,-1);disp[:,:,0]=S@(B@U[:289]).T;disp[:,:,2]=S@(B@U[289:]).T
    body=A[None,:,:]+disp;c=np.cos(Y[:,4,None]);s=np.sin(Y[:,4,None]);Q=np.stack([Y[:,0,None]+c*body[:,:,0]-s*body[:,:,2],body[:,:,1],Y[:,1,None]-s*body[:,:,0]-c*body[:,:,2]],-1)
 elif 'flip' in name:
  ts=np.arange(-60,481)/10;Q=np.broadcast_to(A,(len(ts),125,3)).copy()
  with h5py.File(H/'production'/name/'simulation.h5') as f:
   for k,t in enumerate(ts):
    state=f['trajectory/state'][int(round((min(t,3)+6)*60))].reshape(129,129,5)[::32,::32]
    if t>3:state=state.copy();state[:,:,1]-=.4*(t-3)
    Q[k,:,0]=np.repeat(state[:,None,:,0],5,axis=1).ravel();Q[k,:,2]=np.repeat(state[:,None,:,1],5,axis=1).ravel()
 else:
  spec=importlib.util.spec_from_file_location('highres_roll_dust',H/'dust-roll/solve.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);ts=np.arange(-30,481)/10;c=1 if name=='dust_rel_roll' else 299792458;Q=np.array([m.state(A,t,c)[:,:3] for t in ts])
 save(name,ts,Q)
template=(O/'preview-template.html').read_text(encoding='utf8').replace('低分辨率预览','高精度结果预览').replace('8³ 网格','48³ 网格').replace('4 阶小应变模态','16 阶小应变模态').replace('尘埃采用 9³ 标签点','翻转尘埃采用 129² 轨迹并沿轴向延拓，滚转尘埃采用解析模板（65³ 参考标签）')
(H/'preview-template.html').write_text(template,encoding='utf8')
source=(O/'make_preview.py').read_text(encoding='utf8').replace("O/'results'/name/'simulation.h5'","O/'preview-data'/name/'simulation.h5'")
source=source.replace("ts=f['t'][:][::3];q=f['q'][::3].reshape(-1,9,9,9,3)[:,::2,::2,::2].reshape(-1,125,3).astype('<f4')","ts=f['t'][:];q=f['q'][:].astype('<f4')")
source=source.replace('4 阶小应变模态','16 阶小应变模态').replace('8³ 非线性有限元','48³ 非线性有限元').replace('低分辨率预览','高精度结果预览')
(H/'make_preview.py').write_text(source,encoding='utf8')
source=(O/'verify_preview.cjs').read_text(encoding='utf8');(H/'verify_preview.cjs').write_text(source,encoding='utf8')
print('Preview sources prepared. Run highres/make_preview.py next.')
