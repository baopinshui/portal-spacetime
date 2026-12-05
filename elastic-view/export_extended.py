"""Package saved production results; never evolve or modify a simulation.

FEM surfaces retain every n=48 surface node, at 30 Hz. Stress is evaluated
at full-state checkpoints and interpolated in time, explicitly in metadata.
The modal surface uses the independently audited p16 display reconstruction.
Dust is sampled from its saved exact template, with a rest-frame strain.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
import sys,pathlib,json,gzip,struct,time,importlib.util,base64
import numpy as np,h5py
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'offline-solid'/'si'))
import export_results as ex
OUT=ROOT/'examples'/'extended-results';OUT.mkdir(exist_ok=True)
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
preview=module('extended_fields',ROOT/'offline-solid/roll/make_preview.py')
dust=module('extended_dust',ROOT/'offline-dust/roll/solve.py')

def world(q,t,c,ch,geom):
    if ch==2:return q,np.broadcast_to(t[:,None],q.shape[:-1])
    roll=geom['motion']=='roll';exit=geom['exitX'];radius=geom['radius'];speed=geom['speed'];omega=geom['omega']
    if ch==0:
        xyz=q.copy();xyz[...,0]+=exit;xyz[...,2]=.3-ex.L-q[...,2];return xyz,np.broadcast_to(t[:,None],q.shape[:-1])
    gamma=1/np.sqrt(1-(speed/c)**2);angle=gamma*t*omega;co=np.cos(angle)[:,None];sn=np.sin(angle)[:,None];z=.3+q[...,2]-ex.L
    if roll:
        xyz=np.stack([geom['entryX']-q[...,0]*co-q[...,1]*sn,-q[...,0]*sn+q[...,1]*co,z],-1)
        return xyz,np.broadcast_to(t[:,None],q.shape[:-1])
    return np.stack([(radius+q[...,0])*co-gamma*z*sn,q[...,1],-(radius+q[...,0])*sn-gamma*z*co],-1),gamma*(t[:,None]+speed*z/c**2)

def geometry(roll=False,radius=3):
    return dict(motion='roll' if roll else 'orbit',radius=radius,exitX=-3 if roll else -10,entryX=3 if roll else radius,speed=0 if roll else .4,omega=.25 if roll else .4/radius)

def pack(name,qstrain,stress,t,material,tris,patches,meta,volume=None,volume_n=0):
    nodes=ex.tree(material,tris,patches);nb=(len(t)-2)//60+1;nf=(len(t)-2)//6+1
    bounds=np.empty((3,nb,len(nodes),3,4),np.float32);fine=np.empty((3,nf,len(patches),2,4),np.float32)
    patchids=np.array([np.unique(tris[s:s+n]) for s,n in patches])
    for ch in range(3):
        for b in range(nf):
            first=b*6;last=min(first+7,len(t));xyz,T=world(np.asarray(qstrain[first:last,:,:3],float),t[first:last],meta['c'],ch,meta['geometry'])
            lo=xyz[:,patchids].min((0,2));hi=xyz[:,patchids].max((0,2));pad=8e-6*np.maximum(1,np.maximum(abs(lo),abs(hi)))
            fine[ch,b,:,0,:3]=lo-pad;fine[ch,b,:,1,:3]=hi+pad;fine[ch,b,:,0,3]=T[:,patchids].min((0,2))-2e-5;fine[ch,b,:,1,3]=T[:,patchids].max((0,2))+2e-5
        for b in range(nb):
            first=b*60;last=min(first+61,len(t));xyz,T=world(np.asarray(qstrain[first:last,:,:3],float),t[first:last],meta['c'],ch,meta['geometry'])
            for j,(ids,child,count,skip) in enumerate(nodes):
                lo=xyz[:,ids].min((0,1));hi=xyz[:,ids].max((0,1));pad=8e-6*np.maximum(1,np.maximum(abs(lo),abs(hi)))
                bounds[ch,b,j]=[[*(lo-pad),T[:,ids].min()-2e-5],[*(hi+pad),T[:,ids].max()+2e-5],[child,count,skip,0]]
    arrays=dict(qstrain=np.asarray(qstrain,dtype='<f4'),stress=np.asarray(stress,dtype='<f4'),material=material.astype('<f4'),triangles=tris.astype('<i4'),bounds=bounds,fineBounds=fine)
    if volume is not None:arrays['volumeMap']=np.asarray(volume,dtype='<i4')
    meta.update(formatRevision=2,frames=len(t),vertices=len(material),triangles=len(tris),nodes=len(nodes),blocks=nb,blockFrames=60,fineBlockFrames=6,fineBlocks=nf,patches=len(patches),volumeN=volume_n,start=float(t[0]),end=float(t[-1]),dt=float(t[1]-t[0]),maxStrain=float(qstrain[:,:,3].max()),maxStress=float(stress.max()),arrays={})
    offset=0
    for k,v in arrays.items():
        assert np.isfinite(v).all(),k
        meta['arrays'][k]=dict(offset=offset,shape=list(v.shape),dtype=str(v.dtype),bytes=v.nbytes);offset+=v.nbytes
    header=json.dumps(meta,ensure_ascii=False,separators=(',',':')).encode()
    with gzip.open(OUT/(name+'.psolid.gz'),'wb',compresslevel=2) as f:
        f.write(b'PSOLID01'+struct.pack('<I',len(header))+header)
        for v in arrays.values():f.write(v.tobytes())
    (OUT/(name+'.metadata.json')).write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    print('PACKED',name,len(t),len(material),flush=True)

def fem(name,path,c,geom):
    n=48;grid,ids,material,tris,patches=ex.grid(n);ids,material,volume=ex.with_volume(grid,ids,n)
    selected=grid[ids];minus=[];plus=[]
    for axis in range(3):
        lo=selected.copy();lo[:,axis]=np.minimum(lo[:,axis],n-1);hi=lo.copy();hi[:,axis]+=1
        minus.append(lo@[1,49,49**2]);plus.append(hi@[1,49,49**2])
    cell=np.minimum(selected,47);quad=8*(cell@[1,48,48**2])+(selected-cell)@[1,2,4]
    with h5py.File(path,'r') as f:
        cfg=json.loads(f.attrs['config_json']);ts=f['trajectory/tau'][:];take=np.arange(0,len(ts),2);t=ts[take]
        qout=np.memmap(OUT/(name+'.working'),mode='w+',dtype='<f4',shape=(len(t),len(ids),4));eps=1 if c==1 else 0;rho=1 if c==1 else 1000
        for j,k in enumerate(take):
            q=f['trajectory/q'][k];v=f['trajectory/v'][k];qout[j,:,:3]=q[ids];qout[j,:,3]=preview.fields(q,v,ids,minus,plus,cfg,eps)
            if j%300==0:print(name,'geometry',j,'/',len(t),flush=True)
        checks=sorted([(float(g.attrs['tau']),g.name) for g in f['checkpoints'].values()]+[(float(f['final'].attrs['tau']),'final')]);stress=[];times=[]
        for tau,key in checks:
            st=f[key+'/state'][:];nv=49**3;q=st[:3*nv].reshape(-1,3);v=st[3*nv:6*nv].reshape(-1,3);Z=st[6*nv:6*nv+72*48**3].reshape(-1,3,3)[quad]
            stress.append(preview.fields(q,v,ids,minus,plus,cfg,eps,Z,rho)[1]);times.append(tau)
        ix=np.clip(np.searchsorted(times,t,side='right')-1,0,len(times)-2);u=(t-np.array(times)[ix])/(np.array(times)[ix+1]-np.array(times)[ix]);stress=np.array(stress);values=(1-u[:,None])*stress[ix]+u[:,None]*stress[ix+1]
        meta=dict(source=str(path.relative_to(ROOT)),sourceConfig=cfg,c=c,geometry=geom,kind='FEM 48³',surfaceN=48,strainDefinition='max abs principal rest-frame engineering strain',stressDefinition='maximum absolute principal Cauchy stress; linearly interpolated between full-state checkpoints',stressUnit='rho0 c0²' if c==1 else 'Pa',stressTimes=times,offset=cfg['geometry']['cube_radial_offset'],displayHz=30,simulationHz=60)
        pack(name,qout,values,t,material,tris,patches,meta,volume,24)
    del qout
    (OUT/(name+'.working')).unlink()

def hard():
    name='si_hard_roll';p=json.loads((ROOT/'offline-solid/roll/preview-data'/f'{name}.json').read_text(encoding='utf8'));flat=np.frombuffer(gzip.decompress(base64.b64decode(p['binary'])),dtype='<f4')
    a={k:flat[v['offset']:v['offset']+np.prod(v['shape'])].reshape(v['shape']) for k,v in p['layout'].items()}
    grid,ids,material,tris,patches=ex.grid(16);lookup={tuple(np.round(r,6)):j for j,r in enumerate(p['reference'])};indices=[lookup[tuple(np.round(r,6))] for r in material]
    old=np.array(p['times']);t=np.arange(round((old[-1]-old[0])*30)+1)/30+old[0];ix=np.clip(np.searchsorted(old,t,side='right')-1,0,len(old)-2);h=old[ix+1]-old[ix];u=(t-old[ix])/h
    q0=a['q'][ix][:,indices];q1=a['q'][ix+1][:,indices];v0=a['v'][ix][:,indices];v1=a['v'][ix+1][:,indices];U=u[:,None,None];H=h[:,None,None]
    q=(2*U**3-3*U**2+1)*q0+(U**3-2*U**2+U)*H*v0+(-2*U**3+3*U**2)*q1+(U**3-U**2)*H*v1
    strain=(1-u[:,None])*a['strain'][ix][:,indices]+u[:,None]*a['strain'][ix+1][:,indices];stress=(1-u[:,None])*a['stress'][ix][:,indices]+u[:,None]*a['stress'][ix+1][:,indices]
    meta=dict(source=p['source'],c=p['c'],geometry=geometry(True),kind='p16 · 7359 三维弹性模态',surfaceN=16,offset=0,stressUnit='Pa',stressDefinition='maximum absolute principal Cauchy stress',strainDefinition='maximum absolute principal infinitesimal strain',displayReconstruction='audited p16 surface, 16 cells/edge, Hermite time interpolation',displayHz=30)
    pack(name,np.concatenate([q,strain[:,:,None]],axis=2),stress,t,material,tris,patches,meta)

def dust_cube(c,name):
    n=32;g,ids,material,tris,patches=ex.grid(n);volume_ids=np.flatnonzero(np.all(g%2==0,axis=1));extra=volume_ids[~np.isin(volume_ids,ids)];ids=np.r_[ids,extra];material=g[ids]*.88/n-.44;lookup=np.full(len(g),-1);lookup[ids]=np.arange(len(ids));volume=lookup[volume_ids]
    t=np.arange(-90,1441)/30;gamma=1/np.sqrt(1-(.5/c)**2);movie=np.empty((len(t),len(ids),4),np.float32)
    # F maps proper material labels into the shared chart. The local rest
    # metric adds gamma² u²/c² along s, removing Lorentz contraction.
    for i,tau in enumerate(t):
        q=dust.state(material,tau,c)[:,:3];s=q[:,2];theta=dust.OMEGA*(material[:,2]/gamma-dust.A+dust.L-dust.integrated_profile(s))/dust.U;cs=np.cos(theta);sn=np.sin(theta);k=dust.OMEGA*(1-dust.smooth(s))/(gamma*dust.U)
        F=np.zeros((len(ids),3,3));F[:,0,0]=-cs;F[:,1,0]=-sn;F[:,0,1]=-sn;F[:,1,1]=cs;F[:,0,2]=-q[:,1]*k;F[:,1,2]=q[:,0]*k;F[:,2,2]=1/gamma
        C=F.swapaxes(1,2)@F;C[:,2,2]+=(.5/c)**2
        strain=np.max(abs(np.sqrt(np.maximum(0,np.linalg.eigvalsh(C)))-1),axis=1);movie[i,:,:3]=q;movie[i,:,3]=strain
    meta=dict(source=f'offline-dust/roll/results/{"relativistic" if c==1 else "si"}/simulation.h5',c=c,geometry=geometry(True),kind='尘埃立方体 · 精确测地线',matter='dust',surfaceN=n,offset=0,stressUnit='',stressDefinition='none: noninteracting particles',strainDefinition='max abs principal engineering strain of particle-label map in instantaneous local rest frame; no elastic force',displayHz=30)
    pack(name,movie,np.zeros(movie.shape[:2],np.float32),t,material,tris,patches,meta,volume,16)

if __name__=='__main__':
    tasks=[('rel_roll',lambda:fem('rel_roll',ROOT/'offline-solid/roll/rel/results/production_n48/simulation.h5',1,geometry(True))),('si_soft_roll',lambda:fem('si_soft_roll',ROOT/'offline-solid/roll/soft/results/production_n48/simulation.h5',299792458,geometry(True))),('rel_flip_edge_far',lambda:fem('rel_flip_edge_far',ROOT/'offline-solid/results/production_edge_far_n48/simulation.h5',1,geometry(False,2))),('si_hard_roll',hard),('dust_rel_roll',lambda:dust_cube(1,'dust_rel_roll')),('dust_si_roll',lambda:dust_cube(299792458,'dust_si_roll'))]
    for name,run in tasks:
        if len(sys.argv)>1 and name not in sys.argv[1:]:continue
        if (OUT/(name+'.metadata.json')).exists():print('CACHED',name,flush=True);continue
        run()
