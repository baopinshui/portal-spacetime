"""Export the actual FEM surface, material scalars and conservative swept boxes.

No new mechanical model is solved. Between full checkpoints only the local
Maxwell internal variable is reconstructed from the saved 60 Hz Hermite field.
The reconstruction error is measured against the next complete checkpoint.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','4')
import pathlib,sys,json,time,gzip,hashlib,struct
import numpy as np,h5py
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'offline-solid'/'si'))
from hard_elastic import shapes
from hard_rigid import basis
OUT=ROOT/'examples'/'elastic-results';OUT.mkdir(exist_ok=True)
C=299792458.;L=np.pi*.12/2

def grid(n):
 k,j,i=np.meshgrid(np.arange(n+1),np.arange(n+1),np.arange(n+1),indexing='ij')
 g=np.stack([i,j,k],-1).reshape(-1,3);ids=np.flatnonzero(np.any((g==0)|(g==n),axis=1));a=g[ids]*.88/n-.44
 lookup=np.full(len(g),-1,dtype=int);lookup[ids]=np.arange(len(ids));patches=[];tris=[]
 # 4x4 material quads per BVH leaf, consistently oriented and triangulated.
 ix=lambda q:lookup[q[0]+(n+1)*(q[1]+(n+1)*q[2])]
 for axis in range(3):
  u,v=(axis+1)%3,(axis+2)%3
  for side in [0,n]:
   for p in range(0,n,4):
    for r in range(0,n,4):
     start=len(tris)
     for x in range(p,min(p+4,n)):
      for y in range(r,min(r+4,n)):
       row=[]
       for dx,dy in [(0,0),(1,0),(1,1),(0,1)]:
        z=[0,0,0];z[axis]=side;z[u]=x+dx;z[v]=y+dy;row.append(ix(z))
       if side==0:row=row[::-1]
       # Sort vertices globally: every temporal prism shares the same diagonal.
       tris.extend([sorted([row[0],row[1],row[2]]),sorted([row[0],row[2],row[3]])])
     patches.append((start,len(tris)-start))
 return g,ids,a,np.array(tris,np.int32),patches

def tree(a,tris,patches):
 nodes=[]
 def rec(items):
  idx=len(nodes);nodes.append(None)
  verts=np.unique(tris[np.concatenate([np.arange(*[patches[k][0],sum(patches[k])]) for k in items])])
  if len(items)==1:child=-patches[items[0]][0]-1;count=patches[items[0]][1]
  else:
   centers=np.array([a[np.unique(tris[s:s+n])].mean(0) for s,n in [patches[k] for k in items]])
   axis=np.ptp(centers,axis=0).argmax();order=np.argsort(centers[:,axis]);mid=len(items)//2
   child=rec([items[k] for k in order[:mid]]);rec([items[k] for k in order[mid:]]);count=0
  nodes[idx]=(verts,child,count,len(nodes));return idx
 rec(list(range(len(patches))));return nodes

def with_volume(g,ids,n):
 # Interior display lattice samples the n=48 solution at every second node;
 # exterior retains every original surface node. It is not a coarser solve.
 step=n//24;take=np.flatnonzero(np.all(g%step==0,axis=1));extra=take[~np.isin(take,ids)];allids=np.r_[ids,extra]
 lookup=np.full(len(g),-1,dtype=np.int32);lookup[allids]=np.arange(len(allids));return allids,g[allids]*.88/n-.44,lookup[take]

def world(q,t,c,side):
 if side==0:
  xyz=q.copy();xyz[...,0]-=10;xyz[...,2]=.3-L-q[...,2];T=np.broadcast_to(t[...,None],q.shape[:-1]);return xyz,T
 gamma=1/np.sqrt(1-(.4/c)**2);theta=gamma*t*.4/3;co=np.cos(theta)[...,None];sn=np.sin(theta)[...,None];z=.3+q[...,2]-L
 xyz=np.stack([(3+q[...,0])*co-gamma*z*sn,q[...,1],-(3+q[...,0])*sn-gamma*z*co],-1)
 T=gamma*(t[...,None]+(.4/c)*(z/c));return xyz,T

def bounds(q,t,c,nodes):
 # Two-second temporal blocks; bounds cover every vertex of the actual
 # piecewise-affine spacetime tetrahedra, so cannot miss their interiors.
 stride=60;nb=(len(t)-2)//stride+1;out=np.zeros((3,nb,len(nodes),3,4),np.float32)
 for ch in range(3):
  for block in range(nb):
   lo=block*stride;hi=min(lo+stride+1,len(t));part=np.array(q[lo:hi,:,:3],dtype=float);ts=t[lo:hi]
   xyz,T=(part,np.broadcast_to(ts[:,None],part.shape[:-1])) if ch==2 else world(part,ts,c,ch)
   for j,(ids,child,count,skip) in enumerate(nodes):
    low=xyz[:,ids].min((0,1));high=xyz[:,ids].max((0,1));pad=8e-6*np.maximum(1,np.maximum(abs(low),abs(high)))
    out[ch,block,j,0]=[* (low-pad),T[:,ids].min()-2e-5]
    out[ch,block,j,1]=[* (high+pad),T[:,ids].max()+2e-5]
    out[ch,block,j,2]=[child,count,skip,0]
 return out

def fine_bounds(q,t,c,tris):
 # A second temporal level avoids testing sixty frames per material patch.
 # Every surface patch contains exactly 32 triangles and 25 vertices.
 ids=np.array([np.unique(p) for p in tris.reshape(-1,32,3)]);stride=6;nb=(len(t)-2)//stride+1
 out=np.empty((3,nb,len(ids),2,4),np.float32)
 for ch in range(3):
  for b in range(nb):
   lo=b*stride;hi=min(lo+stride+1,len(t));part=np.asarray(q[lo:hi,:,:3],dtype=float);ts=t[lo:hi]
   xyz,T=(part,np.broadcast_to(ts[:,None],part.shape[:-1])) if ch==2 else world(part,ts,c,ch)
   low=xyz[:,ids].min((0,2));high=xyz[:,ids].max((0,2));pad=8e-6*np.maximum(1,np.maximum(abs(low),abs(high)))
   out[ch,b,:,0,:3]=low-pad;out[ch,b,:,1,:3]=high+pad;out[ch,b,:,0,3]=T[:,ids].min((0,2))-2e-5;out[ch,b,:,1,3]=T[:,ids].max((0,2))+2e-5
 return out

KERNEL=r'''
extern "C" __global__ void sample(const double* Q,const double* VV,const int* ids,const int* adj,double* Z,double* dZ,float* result,int nv,double dx,double eps,double speed,double rho,int write){
 int i=blockIdx.x*blockDim.x+threadIdx.x;if(i>=nv)return;int vi=ids[i];V q=vec(Q+3*vi),v=vec(VV+3*vi);M F;
 for(int j=0;j<3;j++){int a=adj[6*i+2*j],b=adj[6*i+2*j+1];for(int k=0;k<3;k++)F(k,j)=(Q[3*b+k]-Q[3*a+k])/dx;}
 M zz=mat(Z+9*i),Zi=inv(zz);Metric m=metric(q,false,speed,3.,speed/3.,eps);V u=v+m.beta;double l2=1+eps*(m.nu-dot(u,u)),l=sqrt(l2),J=fabs(det(F))*m.N/l,Jz=sqrt(det(zz)),Je=J/Jz;
 M H=ident()+outer(u,u)*(eps/l2),C=tr(F)*H*F;M dz=(C-zz*(.5*(trace(C*Zi)-Je*Je)))*(l/.4);for(int j=0;j<9;j++)dZ[9*i+j]=dz.x[j];
 if(write){M Hr=ident()+outer(u,u)*(eps/(l*(m.N+l))),Fr=Hr*F,FF=Fr*tr(Fr),FV=Fr*Zi*tr(Fr);
  M sig=FF*(.18/(J*J))+FV*(.1/(J*Je));double pressure=(.18*(J*J-trace(C))/(J*J)+.1*(Je*Je-trace(C*Zi))/(J*Je))*.5;sig=sig+ident()*pressure;
  double mean=trace(sig)/3,dev=0;for(int a=0;a<3;a++)for(int b=0;b<3;b++){double z=sig(a,b)-(a==b?mean:0);dev+=z*z;}
  V ev=eigenvalues(C);double strain=fmax(fabs(sqrt(fmax(0.,ev[0]))-1),fabs(sqrt(fmax(0.,ev[2]))-1));
  result[5*i]=q[0];result[5*i+1]=q[1];result[5*i+2]=q[2];result[5*i+3]=strain;result[5*i+4]=rho*sqrt(1.5*dev);
 }
}
'''

def soft(path,name,c):
 import cupy as cp
 from gpu import source
 # Reuse the project's CUDA-qualified SI helpers; no native solver invocation.
 head=source().split('struct Material')[0]
 eigen=(ROOT/'offline-solid'/'gpu.py').read_text();eigen=eigen[eigen.index('__device__ V eigenvalues'):eigen.index('extern "C" __global__ void diagnostic_points')]
 kernel=cp.RawModule(code=head+eigen+KERNEL,options=('--std=c++17',)).get_function('sample')
 with h5py.File(path) as f:
  cfg=json.loads(f.attrs['config_json']);n=cfg['n'];g,ids,a,tris,patches=grid(n);ids,a,volume=with_volume(g,ids,n);nv=len(ids);adj=[];qi=[]
  for p in g[ids]:
   cell=np.minimum(p,n-1);bits=p-cell;b=int(bits@[1,2,4]);e=int(cell@[1,n,n*n]);qi.append(8*e+b);row=[]
   for axis in range(3):
    v0=p.copy();v1=p.copy();v0[axis]=cell[axis];v1[axis]=cell[axis]+1
    row.extend([v0@[1,n+1,(n+1)**2],v1@[1,n+1,(n+1)**2]])
   adj.append(row)
  qi=np.array(qi);did=cp.asarray(ids.astype('i4'));dadj=cp.asarray(np.array(adj,np.int32));ts=f['trajectory/tau'][:];take=np.arange(0,len(ts),2);t=ts[take];raw=OUT/(name+'.raw');movie=np.memmap(raw,mode='w+',shape=(len(t),nv,5),dtype='<f4')
  checks=sorted((float(v.attrs['tau']),v.name) for v in f['checkpoints'].values());checkdict={round(t,8):key for t,key in checks};checkdict[round(float(f['final'].attrs['tau']),8)]='final'
  def state_z(key):return f[key+'/state'][6*(n+1)**3:6*(n+1)**3+72*n**3].reshape(-1,3,3)[qi]
  z=cp.asarray(state_z(checkdict[round(ts[0],8)]));dz=cp.empty_like(z);out=cp.empty((nv,5),dtype='f4');rho=1000. if c>1 else 1.;eps=0. if c>1e6 else 1/c**2;errs=[];geomerr=0;lastframe=None
  q0=cp.asarray(f['trajectory/q'][0]);v0=cp.asarray(f['trajectory/v'][0]);blocks=((nv+127)//128,);args=(did,dadj)
  def call(q,v,Z,write=False):
   kernel(blocks,(128,),(q,v,*args,Z,dz,out,np.int32(nv),np.float64(.88/n),np.float64(eps),np.float64(.4),np.float64(rho),np.int32(write)))
   return dz.copy()
  start=time.perf_counter()
  for k,t0 in enumerate(ts):
   if k and round(t0,8) in checkdict:
    exact=cp.asarray(state_z(checkdict[round(t0,8)]));errs.append(float(cp.max(cp.abs(z-exact))));z=exact
   if k%2==0:call(q0,v0,z,True);movie[k//2]=cp.asnumpy(out)
   if k==len(ts)-1:break
   q1=cp.asarray(f['trajectory/q'][k+1]);v1=cp.asarray(f['trajectory/v'][k+1]);dt=float(ts[k+1]-t0)
   def interp(u):
    Q=(2*u**3-3*u*u+1)*q0+(u**3-2*u*u+u)*dt*v0+(-2*u**3+3*u*u)*q1+(u**3-u*u)*dt*v1
    V=(6*u*u-6*u)/dt*(q0-q1)+(3*u*u-4*u+1)*v0+(3*u*u-2*u)*v1
    return Q,V
   for sub in range(5):
    x=sub/5;h=dt/5;qa,va=interp(x);qm,vm=interp(x+.1);qb,vb=interp(x+.2)
    k1=call(qa,va,z);k2=call(qm,vm,z+h*k1/2);k3=call(qm,vm,z+h*k2/2);k4=call(qb,vb,z+h*k3);z+=(h/6)*(k1+2*k2+2*k3+k4)
   q0,v0=q1,v1
   if k%300==0:print(name,k,'/',len(ts),'seconds',round(time.perf_counter()-start),flush=True)
  movie.flush();meta={'source':str(path.relative_to(ROOT)),'sourceConfig':cfg,'maxRelaxationReconstructionError':max(errs,default=0),'relaxationCheckpointErrors':errs,'surfaceN':n,'stressUnit':'Pa' if c>1 else 'rho0 c0^2','strainDefinition':'max abs principal engineering strain sqrt(eig(C))-1','stressDefinition':'rest-frame von Mises Cauchy stress','displayHz':30,'simulationHz':60,'c':c,'kind':'FEM','offset':cfg['geometry']['cube_radial_offset']}
 return finish(name,movie,t,a,tris,patches,meta,start,volume)

def hard(path,name):
 from hard_reader import reconstruct
 start=time.perf_counter();n=24;g,ids,a,tris,patches=grid(n);ids,a,volume=with_volume(g,ids,n)
 with h5py.File(path) as f:
  ts=f['t'][:];take=np.arange(0,len(ts),8);t=ts[take];summary=json.loads(f.attrs['summary_json']);U=f['eigenvectors'][:];Y=f['rigid_state'][take]+f['rigid_first_order_correction'][take];S=f['elastic_state'][take]
  B,Gx,Gz=shapes(a[:,[0,2]],summary['polynomial_order'],True);nb=B.shape[1];movie=np.memmap(OUT/(name+'.raw'),mode='w+',shape=(len(t),len(a),5),dtype='<f4')
  for i,(y,s) in enumerate(zip(Y,S)):
   coef=U@s;u=np.column_stack([B@coef[:nb,0],B@coef[nb:,0]]);q=a.copy();q[:,[0,2]]=y[:2]+(a[:,[0,2]]+u)@basis(y[4]).T
   e=np.stack([Gx@coef[:nb,0],.5*(Gz@coef[:nb,0]+Gx@coef[nb:,0]),Gz@coef[nb:,0]],-1);z=np.stack([Gx@coef[:nb,2],.5*(Gz@coef[:nb,2]+Gx@coef[nb:,2]),Gz@coef[nb:,2]],-1)
   st=2*1000*(4.5e6*e+2.5e6*(e-z));vm=np.sqrt(st[:,0]**2+st[:,2]**2-st[:,0]*st[:,2]+3*st[:,1]**2);ev=(e[:,0]+e[:,2])/2;d=np.hypot((e[:,0]-e[:,2])/2,e[:,1]);strain=np.maximum(abs(ev-d),abs(ev+d));movie[i]=np.column_stack([q,strain,vm])
  meta={'source':str(path.relative_to(ROOT)),'sourceSummary':summary,'surfaceN':n,'stressUnit':'Pa','strainDefinition':'max abs principal infinitesimal strain','stressDefinition':'rest-frame von Mises Cauchy stress','displayHz':30,'simulationHz':240,'c':C,'kind':'Legendre p16 / 575 elastic modes','offset':{'near':-1,'center':0,'far':1}[name.split('_')[-1]]}
 return finish(name,movie,t,a,tris,patches,meta,start,volume)

def finish(name,movie,t,a,tris,patches,meta,start,volume):
 nodes=tree(a,tris,patches);bb=bounds(movie,t,meta['c'],nodes);meta.update(frames=len(t),vertices=len(a),triangles=len(tris),nodes=len(nodes),blocks=bb.shape[1],blockFrames=60,start=float(t[0]),dt=float(t[1]-t[0]),end=float(t[-1]),maxStrain=float(movie[:,:,3].max()),maxStress=float(movie[:,:,4].max()))
 arrays={'qstrain':np.array(movie[:,:,:4]),'stress':np.array(movie[:,:,4]),'material':a.astype('<f4'),'triangles':tris.astype('<i4'),'bounds':bb,'volumeMap':volume.astype('<i4'),'fineBounds':fine_bounds(movie,t,meta['c'],tris)};meta['volumeN']=24;meta['formatRevision']=2;meta['fineBlockFrames']=6;meta['fineBlocks']=arrays['fineBounds'].shape[1];meta['patches']=len(patches)
 offset=0;meta['arrays']={}
 for k,v in arrays.items():meta['arrays'][k]={'offset':offset,'shape':list(v.shape),'dtype':str(v.dtype),'bytes':v.nbytes};offset+=v.nbytes
 header=json.dumps(meta,ensure_ascii=False,separators=(',',':')).encode();dest=OUT/(name+'.psolid.gz')
 with gzip.open(dest,'wb',compresslevel=3) as out:
  out.write(b'PSOLID01');out.write(struct.pack('<I',len(header)));out.write(header)
  for v in arrays.values():out.write(v.tobytes())
 meta['exportSeconds']=time.perf_counter()-start;meta['compressedBytes']=dest.stat().st_size;meta['sha256']=hashlib.sha256(dest.read_bytes()).hexdigest();(OUT/(name+'.metadata.json')).write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8');print('DONE',name,meta['exportSeconds'],dest.stat().st_size,flush=True)
 # The temporary mapped surface is task-owned; retain until the export audit.
 return meta

if __name__=='__main__':
 selected=sys.argv[1:] or [m+'_'+p for m in ['rel','soft','hard'] for p in ['near','center','far']]
 for name in selected:
  m,p=name.split('_');path=ROOT/'offline-solid'/('results' if m=='rel' else 'si/results')/(f'production_axis15_{p}_n48' if m=='rel' else f'soft_{p}_n48_fine_dt' if m=='soft' else f'hard_{p}_p16_dt240')/'simulation.h5'
  if (OUT/(name+'.metadata.json')).exists() and json.loads((OUT/(name+'.metadata.json')).read_text(encoding='utf8')).get('formatRevision')==2:print('already exported',name,flush=True);continue
  (hard(path,name) if m=='hard' else soft(path,name,1. if m=='rel' else C))
