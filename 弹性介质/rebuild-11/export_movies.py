"""Export only the new high-resolution solutions into the existing movie format."""
import os
os.environ['OPENBLAS_NUM_THREADS']='4'
from pathlib import Path
import sys,json,time,types,importlib.util
import numpy as np,h5py
O=Path(__file__).resolve().parent;ROOT=O.parent;E=ROOT/'elastic-view';H=O/'highres'
sys.path.insert(0,str(E))
import export_extended as ext
ex=ext.ex;ex.L=.3;OUT=ext.OUT
original_pack=ext.pack
def pack_new(name,q,stress,t,material,tris,patches,meta,volume=None,volume_n=0):
    meta.update(metric='common-motion-flat',a=.3,h=.6/np.pi,L=.3)
    if name.startswith('dust_') and 'roll' in name:
        meta['source']=str((H/'dust-roll/results'/('relativistic' if name=='dust_rel_roll' else 'si')/'simulation.h5').relative_to(ROOT))
    return original_pack(name,q,stress,t,material,tris,patches,meta,volume,volume_n)
ext.pack=pack_new
# Use the exact new point metric for the existing Maxwell field reconstruction.
sys.path.insert(0,str(O/'soft'))
sys.modules.pop('gpu',None);sys.modules.pop('solid',None)
import gpu
source=(E/'export_results.py').read_text(encoding='utf8')
source=source[source.index('def soft('):source.index('\ndef hard(')]
source=source.replace("cfg['geometry']['cube_radial_offset']","cfg['parameters']['offset']")
source=source.replace("np.float64(.4),np.float64(rho)","np.float64(cfg['parameters']['speed']),np.float64(cfg['parameters']['radius']),np.float64(cfg['parameters']['spin']),np.float64(rho)")
ex.KERNEL=ex.KERNEL.replace('double speed,double rho','double speed,double radius,double spin,double rho').replace('metric(q,false,speed,3.,speed/3.,eps)','metric(q,false,speed,radius,spin,eps)')
exec(compile(source,str(E/'export_results.py'),'exec'),ex.__dict__)
ex.OUT=OUT
def finish(name,movie,t,a,tris,patches,meta,start,volume):
    roll='roll' in name;geom=ext.geometry(roll,2 if 'edge' in name else 3)
    meta.update(metric='common-motion-flat',geometry=geom,a=.3,h=.6/np.pi,L=.3)
    ext.pack(name,movie[:,:,:4],movie[:,:,4],t,a,tris,patches,meta,volume,24)
    (OUT/(name+'.field-validation.json')).write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    return meta
ex.finish=finish
def mod(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
ext.dust=mod('new_roll_dust',H/'dust-roll/solve.py')
def dust_flip(name):
    src=(E/'export_dust_flip.py').read_text(encoding='utf8')
    src=src.replace("ROOT/f'offline-dust/results/{case}/simulation.h5'","H/'production'/name/'simulation.h5'")
    src=src.replace("source_n=cfg['n']","source_n=128")
    namespace=ext.__dict__.copy();namespace['H']=H
    exec(compile(src[src.index('def export('):src.index("if __name__")],str(E/'export_dust_flip.py'),'exec'),namespace)
    namespace['export'](1 if name=='dust_rel_flip' else 299792458,name,name)

def hard_roll():
    from numpy.polynomial.legendre import legvander,legder,legval
    path=H/'hardroll/results/hard_p16_dt480/simulation.h5';name='si_hard_roll';p=16
    # The original movie uses the actual Y=0 section. Retain a full volume
    # display lattice so the existing section and translucent surface work.
    g,ids,a,tris,patches=ex.grid(16)
    allids=np.arange(17**3);a=g*.88/16-.44;lookup=np.empty(len(g),int);lookup[ids]=np.arange(len(ids))
    extras=allids[~np.isin(allids,ids)];ordered=np.r_[ids,extras];a=a[ordered];lookup[ordered]=np.arange(len(ordered));volume=lookup[allids]
    with h5py.File(path) as f:
        ts=f['t'][::16];Y=f['rigid_state'][::16]+f['rigid_first_order_correction'][::16]
        U=f['eigenvectors'][:];idx=f['basis_indices'][:];S=f['elastic_state'][::16]
        coef=np.stack([S[:,:,j]@U.T for j in [0,2]],axis=-1)
        q=np.empty((len(ts),len(a),4),np.float32);stress=np.empty(q.shape[:2],np.float32)
        for lo in range(0,len(a),128):
            A=a[lo:lo+128];B=[legvander(A[:,d]/.44,p)*np.sqrt(2*np.arange(p+1)+1) for d in range(3)]
            D=[np.column_stack([legval(A[:,d]/.44,legder(np.eye(p+1)[i]))*np.sqrt(2*i+1)/.44 for i in range(p+1)]) for d in range(3)]
            value=np.prod([B[d][:,idx[:,d+1]] for d in range(3)],axis=0)
            disp=np.zeros((len(ts),len(A),3));grad=np.zeros((len(ts),len(A),3,3,2))
            for c in range(3):
                mask=idx[:,0]==c;disp[:,:,c]=coef[:,mask,0]@value[:,mask].T
                for d in range(3):
                    G=np.prod([(D[k] if k==d else B[k])[:,idx[mask,k+1]] for k in range(3)],axis=0)
                    for j in range(2):grad[:,:,c,d,j]=coef[:,mask,j]@G.T
            strain=.5*(grad[:,:,:,:,0]+grad[:,:,:,:,0].swapaxes(2,3));z=.5*(grad[:,:,:,:,1]+grad[:,:,:,:,1].swapaxes(2,3))
            sig=2000*(4.5e6*strain+2.5e6*(strain-z));dev=sig-np.trace(sig,axis1=2,axis2=3)[:,:,None,None]/3*np.eye(3)
            stress[:,lo:lo+len(A)]=np.sqrt(1.5*np.sum(dev**2,axis=(2,3)))
            body=A+disp;c=np.cos(Y[:,2,None]);s=np.sin(Y[:,2,None]);q[:,lo:lo+len(A),:3]=np.stack([-c*body[:,:,0]-s*body[:,:,1],-s*body[:,:,0]+c*body[:,:,1],body[:,:,2]+Y[:,0,None]],-1)
            q[:,lo:lo+len(A),3]=np.max(abs(np.linalg.eigvalsh(strain)),axis=-1)
            print(name,'points',lo+len(A),'/',len(a),flush=True)
        meta=dict(source=str(path.relative_to(ROOT)),metric='common-motion-flat',c=299792458,geometry=ext.geometry(True),a=.3,h=.6/np.pi,L=.3,kind='p16 / 7359 modes with first-order rigid feedback',surfaceN=16,offset=0,stressUnit='Pa',stressDefinition='rest-frame von Mises Cauchy stress',displayHz=30)
        ext.pack(name,q,stress,ts,a,tris,patches,meta,volume,16)

names=sys.argv[1:] or ['rel_center','soft_center','hard_center','rel_roll','si_soft_roll','si_hard_roll','rel_flip_edge_far','dust_rel_flip','dust_si_flip','dust_rel_roll','dust_si_roll']
for name in names:
    metadata=OUT/(name+'.metadata.json')
    if metadata.exists() and json.loads(metadata.read_text(encoding='utf8')).get('metric')=='common-motion-flat':
        print('CACHED',name,flush=True);continue
    print('BEGIN',name,flush=True)
    if name=='hard_center':ex.hard(H/'hardflip/results/hard_center_p16_dt240/simulation.h5',name)
    elif name=='si_hard_roll':hard_roll()
    elif name.startswith('dust_'):
        if 'flip' in name:dust_flip(name)
        else:ext.dust_cube(1 if name=='dust_rel_roll' else 299792458,name)
        m=json.loads(metadata.read_text(encoding='utf8'));m.update(metric='common-motion-flat',a=.3,h=.6/np.pi,L=.3,source=str((H/('dust-roll/results/'+('relativistic' if 'rel' in name else 'si')+'/simulation.h5') if 'roll' in name else H/'production'/name/'simulation.h5').relative_to(ROOT)))
        metadata.write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf8')
    else:ex.soft(H/'production'/name/'simulation.h5',name,299792458 if 'soft' in name else 1)
    raw=OUT/(name+'.raw')
    if raw.exists():raw.unlink()
    print('DONE',name,flush=True)
