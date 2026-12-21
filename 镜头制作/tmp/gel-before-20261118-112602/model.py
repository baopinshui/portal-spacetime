"""Validated configuration, conforming volume mesh and material definitions."""
from pathlib import Path
import hashlib, json, math
import numpy as np
from initial import MODES,initial_state

HERE = Path(__file__).resolve().parent
NS = 15
PAIRS = np.array([[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]], dtype=np.int32)
PAR_KEYS = ('rho','mu','bulk','muv','relax','yield','hardening','onset','Gf','kind')

def load_config(path=None):
    c=json.loads(Path(path or HERE/'config.json').read_text(encoding='utf-8-sig'))
    validate(c)
    return c

def validate(c):
    g,b,s=c['geometry'],c['body'],c['solver']
    if c['metric']!='symmetric-new-static-isometric-embedding':
        raise ValueError('Wrong metric identifier')
    if not g['static'] or g['gluing']!='preserve' or g['twist']!=0:
        raise ValueError('This experiment supports static, preserving, untwisted mouths only')
    if not (g['R']>0 and 0<g['h']<g['a']) or not math.isclose(g['h'],2*g['a']/math.pi,rel_tol=1e-13):
        raise ValueError('Required shape: R>0, 0<h<a, h=2a/pi')
    if c['units']['c']!=299792458. or c['units']['length']!='m' or c['units']['time']!='s':
        raise ValueError('SI m/s and physical light speed are required')
    e=c['environment']
    if any(e['gravity']) or any(e[k] for k in ['air_drag','self_gravity','portal_backreaction']):
        raise ValueError('Only freely coasting test matter, without gravity/drag/backreaction, is implemented')
    if not (isinstance(s['n'],int) and s['n']>=2 and b['side']>0 and b['speed']>0 and b['front_clearance']>0):
        raise ValueError('Invalid body or mesh')
    if b.get('initial_mode','normal_face') not in MODES:raise ValueError('Unknown initial placement')
    if b.get('initial_mode','normal_face')!='normal_face' and b['center_y']!=0:
        raise ValueError('Radial presets are centered at y=0')
    if not (0<s['cfl']<=.2 and s['duration']>0 and s['fps']==60):
        raise ValueError('Require 0<CFL<=0.2, positive duration and 60 fps')
    dx=b['side']/s['n']
    if s['contact'] and s['contact_diameter_dx']*dx>=min(g['h'],g['a']-g['h']):
        raise ValueError('Contact radius is too large to distinguish different embedded sheets; refine mesh')
    for name,p in c['materials'].items():
        if not all(np.isfinite(float(p[k])) for k in PAR_KEYS):raise ValueError('Nonfinite material')
        if min(p['rho'],p['mu'],p['bulk'],p['relax'],p['onset'],p['Gf'])<=0 or p['muv']<0:
            raise ValueError('Invalid constitutive constants')
        if p['kind'] not in [0,1]:raise ValueError('Unknown material law')
        if p['kind']==1 and (p['yield']<=0 or p['hardening']<0):raise ValueError('Invalid plasticity')
        if p['kind']==0:
            E=young(p,instant=True);ell=dx # conservative longest crack-band length
            if 2*p['Gf']/(E*p['onset']*ell)<=p['onset']:
                raise ValueError(f'{name}: mesh cannot resolve chosen strength and fracture energy; refine n')

def young(p,instant=False):
    mu=p['mu']+(p['muv'] if instant else 0)
    return 9*p['bulk']*mu/(3*p['bulk']+mu)

def source_hashes():
    # Provenance only. Viewer edits and source hashes do not gate resume/run.
    out={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(HERE.iterdir())
            if p.suffix in ['.py','.h','.cu','.cpp','.cjs']}
    return out

def fingerprint(c):
    return hashlib.sha256(json.dumps(c,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def csr(keys,values,count):
    order=np.argsort(keys,kind='stable')
    ptr=np.r_[0,np.cumsum(np.bincount(keys,minlength=count))].astype(np.int32)
    return ptr,np.asarray(values,dtype=np.int32)[order]

def mesh(c,p):
    n=c['solver']['n'];side=c['body']['side'];dx=side/n
    axis=np.linspace(-side/2,side/2,n+1)
    X=np.stack(np.meshgrid(axis,axis,axis,indexing='ij'),axis=-1).reshape(-1,3)
    ids=np.arange((n+1)**3).reshape((n+1,)*3)
    origins=np.stack(np.meshgrid(np.arange(n),np.arange(n),np.arange(n),indexing='ij'),axis=-1).reshape(-1,3)
    # Freudenthal triangulation, identical face diagonals across all cubes.
    import itertools
    parts=[]
    for perm in itertools.permutations(range(3)):
        offsets=[np.zeros(3,dtype=int)]
        for a in perm:
            z=offsets[-1].copy();z[a]+=1;offsets.append(z)
        ix=origins[:,None,:]+np.array(offsets)[None,:,:]
        parts.append(ids[ix[:,:,0],ix[:,:,1],ix[:,:,2]])
    tets=np.concatenate(parts).astype(np.int32)
    D=np.transpose(X[tets[:,1:]]-X[tets[:,:1]],(0,2,1))
    neg=np.linalg.det(D)<0
    old=tets[neg,1].copy();tets[neg,1]=tets[neg,2];tets[neg,2]=old
    D=np.transpose(X[tets[:,1:]]-X[tets[:,:1]],(0,2,1))
    inv=np.linalg.inv(D);vol=np.linalg.det(D)/6
    # Minimum altitude is a conservative crack-band length and acoustic cell size.
    face_area=[]
    for omit in range(4):
        f=X[tets[:,[i for i in range(4) if i!=omit]]]
        face_area.append(np.linalg.norm(np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]),axis=1)/2)
    ell=3*vol/np.max(face_area,axis=0)
    all_edges=np.sort(tets[:,PAIRS].reshape(-1,2),axis=1)
    edges,te=np.unique(all_edges,axis=0,return_inverse=True);edges=edges.astype(np.int32);te=te.reshape(-1,6).astype(np.int32)
    eptr,eids=csr(te.ravel(),np.arange(te.size),len(edges))
    nptr,nids=csr(edges.ravel(),np.arange(edges.size),len(X))
    mass=np.zeros(len(X));np.add.at(mass,tets.ravel(),np.repeat(p['rho']*vol/4,4))
    q,v=initial_state(X,c)
    state=np.zeros((len(tets),NS));state[:,11]=-1
    return dict(reference=X,tets=tets,edges=edges,te=te,inv=inv,vol=vol,ell=ell,eptr=eptr,eids=eids,nptr=nptr,nids=nids,mass=mass,q=q,v=v,state=state)

def plan(c,name):
    p=c['materials'][name];s=c['solver'];dx=c['body']['side']/s['n']
    cp=math.sqrt((p['bulk']+4*(p['mu']+p['muv'])/3)/p['rho'])
    dt=s['cfl']*(dx/math.sqrt(2))/cp
    per_frame=math.ceil(1/(s['fps']*dt));actual_dt=1/(s['fps']*per_frame)
    nn=(s['n']+1)**3;nt=6*s['n']**3;nf=round(s['duration']*s['fps'])+1
    return dict(material=name,geometry=c['geometry'],body=c['body'],nodes=nn,tetrahedra=nt,dx_m=dx,
        min_b_m=c['geometry']['a']-c['geometry']['h'],cells_across_min_b=(c['geometry']['a']-c['geometry']['h'])/dx,
        rho_kg_m3=p['rho'],mass_kg=p['rho']*c['body']['side']**3,E_relaxed_Pa=young(p),E_instant_Pa=young(p,True),
        poisson_relaxed=(3*p['bulk']-2*p['mu'])/(2*(3*p['bulk']+p['mu'])),longitudinal_wave_speed_m_s=cp,
        dt_seconds=actual_dt,steps_per_frame=per_frame,total_steps=per_frame*(nf-1),frames=nf,
        trajectory_uncompressed_GB=nf*(nn*8*8+nt*4*4)/1e9,
        state_checkpoint_GB=(nn*8*8+nt*NS*8)/1e9,formal_run_started=False)
