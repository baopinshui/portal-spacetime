"""Pack only display surfaces from the four saved production calculations.
Original HDF5 files are opened read-only. Stress uses complete checkpoints.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','6')
import pathlib,json,gzip,base64,time
import numpy as np,h5py
HERE=pathlib.Path(__file__).resolve().parent
OUT=HERE/'preview-data';OUT.mkdir(exist_ok=True)
L=np.pi*.12/2;M=16

def mesh():
    k,j,i=np.meshgrid(np.arange(M+1),np.arange(M+1),np.arange(M+1),indexing='ij')
    grid=np.stack([i,j,k],-1).reshape(-1,3)
    keep=np.flatnonzero(np.any((grid==0)|(grid==M),axis=1)|(grid[:,1]==M//2))
    lookup=np.full((M+1)**3,-1);lookup[keep]=np.arange(len(keep))
    faces=[];cut=[];idx=lambda q:int(lookup[q[0]+(M+1)*(q[1]+(M+1)*q[2])])
    for axis in range(3):
        aa,bb=(axis+1)%3,(axis+2)%3
        for side in [0,M]:
            for a in range(M):
                for b in range(M):
                    row=[]
                    for da,db in [(0,0),(1,0),(1,1),(0,1)]:
                        p=[0,0,0];p[axis]=side;p[aa]=a+da;p[bb]=b+db;row.append(idx(p))
                    faces.append(row if side==M else row[::-1])
    for z in range(M):
        for x in range(M):cut.append([idx([x,M//2,z]),idx([x+1,M//2,z]),idx([x+1,M//2,z+1]),idx([x,M//2,z+1])])
    return grid[keep],np.array(faces),np.array(cut)
GRID,FACES,CUT=mesh();REF=GRID*.88/M-.44

def pack(name,meta,arrays):
    layout={};flat=[];offset=0
    for key,a in arrays.items():
        a=np.asarray(a,dtype='<f4');assert np.isfinite(a).all(),key
        layout[key]=dict(offset=offset,shape=list(a.shape));flat.append(a.ravel());offset+=a.size
    blob=base64.b64encode(gzip.compress(np.concatenate(flat).tobytes(),6)).decode()
    obj=dict(meta,layout=layout,binary=blob,nv=len(REF),reference=REF.tolist(),faces=FACES.tolist(),cutFaces=CUT.tolist())
    (OUT/(name+'.json')).write_text(json.dumps(obj,separators=(',',':'),ensure_ascii=False),encoding='utf8')
    print('PACKED',name,'frames',len(meta['times']),'MiB',round(len(blob)/2**20,2),flush=True)

def metric(q,geom,eps):
    s=q[:,2];z=np.clip((s+L)/(2*L),0,1);f=z**3*(10-15*z+6*z*z)
    beta=np.zeros_like(q);N2=np.ones(len(q))
    if geom.get('motion')=='axial_roll':
        beta[:,0]=geom['lab_omega']*f*q[:,1];beta[:,1]=-geom['lab_omega']*f*q[:,0]
    else:
        inside=(s<L)&(s>-L);C=np.where(inside,np.cos(s/.12),0);bp=np.where(inside,np.sin(s/.12),1)
        b=np.where(inside,.3-.12*C,.3+s-L)
        v=geom['center_speed'];r=geom['axis_distance'];a=-f*v*v/(r*(1-v*v));w=-f*v/(r*(1-v*v));x=q[:,0]
        N2=(1+a*x)**2-w*w*x*x*C*C;beta[:,0]=w*b;beta[:,2]=-w*x*bp
    return N2,beta

def fields(qall,vall,ids,minus,plus,cfg,eps,Z=None,rho=1):
    q=qall[ids];v=vall[ids];F=np.stack([(qall[plus[j]]-qall[minus[j]])/(.88/48) for j in range(3)],axis=2)
    N2,beta=metric(q,cfg['geometry'],eps);w=v+beta;l2=N2-eps*np.sum(w*w,axis=1);assert l2.min()>0
    Ft=F.swapaxes(1,2);fw=np.einsum('nij,nj->ni',Ft,w)
    C=Ft@F+eps*np.einsum('ni,nj->nij',fw,fw)/l2[:,None,None]
    ev,U=np.linalg.eigh(C);assert ev.min()>0
    strain=np.max(abs(np.sqrt(ev)-1),axis=1)
    if Z is None:return strain
    root=(U*np.sqrt(ev)[:,None,:])@U.swapaxes(1,2);J=np.sqrt(np.prod(ev,axis=1));Jz=np.sqrt(np.linalg.det(Z));Zi=np.linalg.inv(Z)
    mu=cfg['material']['mu'];muv=cfg['material']['muv']
    G=mu*C+muv*Jz[:,None,None]*(root@Zi@root)
    kap=.5*((mu+muv/Jz)*J-np.trace(G,axis1=1,axis2=2)/J)
    sigma=G/(J*J)[:,None,None]+(kap/J)[:,None,None]*np.eye(3)
    stress=np.max(abs(np.linalg.eigvalsh(sigma)),axis=1)*rho
    return strain,stress,C

def fem(name,path,label,eps,rho):
    if (OUT/(name+'.json')).exists():print('CACHED',name,flush=True);return
    started=time.perf_counter()
    with h5py.File(path) as f:
        cfg=json.loads(f.attrs['config_json']);summary=json.loads(f.attrs['summary_json']);assert cfg['n']==48
        grid=GRID*3;ids=grid[:,0]+49*(grid[:,1]+49*grid[:,2]);minus=[];plus=[]
        for a in range(3):
            lo=grid.copy();lo[:,a]=np.minimum(grid[:,a],47);hi=lo.copy();hi[:,a]+=1
            minus.append(lo[:,0]+49*(lo[:,1]+49*lo[:,2]));plus.append(hi[:,0]+49*(hi[:,1]+49*hi[:,2]))
        base=np.minimum(grid,47);cells=base[:,0]+48*(base[:,1]+48*base[:,2]);bits=(grid[:,0]==48)+2*(grid[:,1]==48)+4*(grid[:,2]==48);quad=8*cells+bits
        ts=f['trajectory/tau'][:];checkpoints=sorted([(float(g.attrs['tau']),g.name) for g in f['checkpoints'].values()]+[(float(f['final'].attrs['tau']),'final')])
        # 15 Hz through the passage, 5 Hz during slow relaxation; always include full-state checkpoints.
        indices=set(np.flatnonzero(((ts<=8)&(np.arange(len(ts))%4==0))|((ts>8)&(np.arange(len(ts))%12==0))).tolist())
        indices|={int(np.argmin(abs(ts-t))) for t,_ in checkpoints};indices.add(len(ts)-1);indices=sorted(indices)
        qs=[];vs=[];strains=[]
        for count,k in enumerate(indices):
            q=f['trajectory/q'][k];v=f['trajectory/v'][k]
            qs.append(q[ids]);vs.append(v[ids]);strains.append(fields(q,v,ids,minus,plus,cfg,eps))
            if count%150==0:print(name,'frame',count,'/',len(indices),flush=True)
        stresses=[];stimes=[];check_error=0.
        nv=49**3;nc=48**3
        for t,key in checkpoints:
            state=f[key+'/state'][:];q=state[:3*nv].reshape(-1,3);v=state[3*nv:6*nv].reshape(-1,3);Z=state[6*nv:6*nv+72*nc].reshape(-1,3,3)[quad]
            strain,stress,C=fields(q,v,ids,minus,plus,cfg,eps,Z,rho)
            stresses.append(stress);stimes.append(t)
            if key=='final':
                raw=f['final/quadrature_diagnostics'][:].reshape(-1,20)[quad,:9].reshape(-1,3,3)
                check_error=float(abs(raw-C).max());assert check_error<1e-9,check_error
        assert np.max(strains[0])<1e-6
    meta=dict(name=name,label=label,kind='fem',motion='roll' if cfg['geometry'].get('motion')=='axial_roll' else 'flip',geometry=cfg['geometry'],times=ts[indices].tolist(),stressTimes=stimes,summary=summary,c=1 if eps else 299792458,stressUnit='m²/s²（应力/ρ₀）' if eps else 'Pa',stressMax=float(np.max(stresses)),strainMax=float(np.max(strains)),source=str(path),description='48³ 单元 · 117649 节点',exportVerification=dict(final_C_max_error=check_error,initial_strain_max=float(np.max(strains[0])),seconds=time.perf_counter()-started))
    pack(name,meta,dict(q=qs,v=vs,strain=strains,stress=stresses))

def hard():
    if (OUT/'si_hard_roll.json').exists():print('CACHED hard',flush=True);return
    from hard import fields as modal_fields,OMEGA,averages
    path=HERE/'results/hard_p16_dt480/simulation.h5';started=time.perf_counter()
    with h5py.File(path) as f:
        ts=f['t'][:];indices=np.unique(np.r_[np.arange(0,np.searchsorted(ts,8),32),np.arange(np.searchsorted(ts,8),len(ts),96),len(ts)-1]).astype(int)
        times=ts[indices];Y=f['rigid_state'][indices]+f['rigid_first_order_correction'][indices];S=f['elastic_state'][indices];U=f['eigenvectors'][:];ids=f['basis_indices'][:];nf=len(times)
        # Project all requested times together; do not reload the 400 MB eigenbasis per frame.
        coef=(U@S.transpose(1,0,2).reshape(len(U[0]),-1));del U,S
        print('hard modal projection ready',nf,flush=True)
        qs=np.empty((nf,len(REF),3));vs=np.empty_like(qs);us=np.empty_like(qs);strains=np.empty((nf,len(REF)));stresses=np.empty_like(strains)
        for first in range(0,len(REF),128):
            A=REF[first:first+128];value,grad=modal_fields(A,ids,coef,True)
            value=value.reshape(len(A),3,nf,3).transpose(2,0,1,3);grad=grad.reshape(len(A),3,3,nf,3).transpose(3,0,1,2,4)
            strain=.5*(grad[:,:,:,:,0]+grad[:,:,:,:,0].swapaxes(2,3));z=.5*(grad[:,:,:,:,2]+grad[:,:,:,:,2].swapaxes(2,3))
            stress=2*1000*(4.5e6*strain+2.5e6*(strain-z))
            strains[:,first:first+len(A)]=np.max(abs(np.linalg.eigvalsh(strain)),axis=2)
            stresses[:,first:first+len(A)]=np.max(abs(np.linalg.eigvalsh(stress)),axis=2)
            for k,y in enumerate(Y):
                cc=np.cos(y[2]);ss=np.sin(y[2]);R=np.array([[-cc,-ss,0],[-ss,cc,0],[0,0,1.]])
                u=value[k,:,:,0]@R.T;r=(A+value[k,:,:,0])@R.T;omega=OMEGA*averages(y[0])[0]
                qs[k,first:first+len(A)]=r+[0,0,y[0]];us[k,first:first+len(A)]=u
                vs[k,first:first+len(A)]=value[k,:,:,1]@R.T+omega*np.column_stack([-r[:,1],r[:,0],np.zeros(len(A))])+[0,0,y[1]]
            print('hard spatial batch',first,'/',len(REF),flush=True)
        summary=json.loads(f.attrs['summary_json'])
    assert np.max(abs(us[0]))<1e-15
    meta=dict(name='si_hard_roll',label='SI 硬材料 · 滚转',kind='modal',motion='roll',geometry=dict(axis_distance=0,center_gamma=1,lab_omega=.25,cube_radial_offset=0),times=times.tolist(),stressTimes=times.tolist(),summary=summary,c=299792458,stressUnit='Pa',stressMax=float(stresses.max()),strainMax=float(strains.max()),source=str(path),description='7359 个三维弹性模态 · 小应变近似',exportVerification=dict(seconds=time.perf_counter()-started))
    pack('si_hard_roll',meta,dict(q=qs,v=vs,strain=strains,stress=stresses,u=us))

def assemble():
    data=[json.loads((OUT/(k+'.json')).read_text(encoding='utf8')) for k in ['rel_roll','si_soft_roll','si_hard_roll','rel_flip_edge_far']]
    html=(HERE/'preview-template.html').read_text(encoding='utf8').replace('__DATA__',json.dumps(data,separators=(',',':'),ensure_ascii=False))
    (HERE/'preview.html').write_text(html,encoding='utf8')
    (HERE/'preview-export-checks.json').write_text(json.dumps({d['name']:d['exportVerification'] for d in data},indent=2))
    print('PREVIEW READY',len(html.encode())/2**20,'MiB',flush=True)

if __name__=='__main__':
    import sys
    if '--assemble' not in sys.argv:
        fem('rel_roll',HERE/'rel/results/production_n48/simulation.h5','相对论材料 · 滚转',1,1)
        fem('si_soft_roll',HERE/'soft/results/production_n48/simulation.h5','SI 软材料 · 滚转',0,1000)
        fem('rel_flip_edge_far',HERE.parent/'results/production_edge_far_n48/simulation.h5','相对论材料 · 边框轴翻转',1,1)
        hard()
    if (HERE/'preview-template.html').exists():assemble()
