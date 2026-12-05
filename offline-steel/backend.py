"""Small CPU reference; shares the current metric, never the running solver's state."""
import ctypes as ct,sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
HERE=Path(__file__).resolve().parent;sys.path.append(str(HERE.parent/'offline-rim'))
from model import mesh,PAR_KEYS
lib=ct.CDLL(str(HERE/'steel_reference.dll'))
P=ct.POINTER(ct.c_double);I=ct.POINTER(ct.c_int)
def ptr(a):return a.ctypes.data_as(P)
def iptr(a):return a.ctypes.data_as(I)
def arr(a):return np.ascontiguousarray(a,dtype=np.float64)
lib.material_test.argtypes=[P,P,P,P,ct.c_double,ct.c_int,P];lib.material_test.restype=ct.c_int
lib.geom.argtypes=[ct.c_int,P,P,P,ct.c_int,P,P,P,P];lib.geom.restype=ct.c_int
lib.evaluate_fem.argtypes=[ct.c_int]*2+[P,I]+[P]*7+[ct.c_int]*2+[I]+[P]*6;lib.evaluate_fem.restype=ct.c_int

def initial_state(count=1):
    state=np.zeros((count,15));state[:,:9]=np.eye(3).ravel();state[:,11]=-1;return state

def material(C,old,p,ell=.01,damage=True):
    C,old,packed=arr(C),arr(old),arr([p[k] for k in PAR_KEYS]);next=np.empty(15);out=np.empty(14)
    if not lib.material_test(ptr(C),ptr(old),ptr(next),ptr(packed),ell,int(damage),ptr(out)):raise ValueError('Invalid steel material trial')
    return out,next

def geometry(q,g,v=None,retract=False):
    q=arr(q);v=np.zeros_like(q) if v is None else arr(v);gg=arr([g[k] for k in ['R','a','h']]);out=np.empty_like(q);normal=np.empty_like(q);accel=np.empty_like(q);residual=np.empty(len(q))
    if not lib.geom(len(q),ptr(q),ptr(v),ptr(gg),int(retract),ptr(out),ptr(normal),ptr(accel),ptr(residual)):raise ValueError('Invalid geometry trial')
    return out,normal,accel,residual

def frames(normal):
    """Householder basis: 3 physical tangent directions, no pole singularity."""
    pivot=np.argmax(np.abs(normal),axis=1);v=normal.copy();rows=np.arange(len(v));v[rows,pivot]+=np.where(v[rows,pivot]>=0,1.,-1.)
    H=np.eye(4)[None]-2*v[:,:,None]*v[:,None,:]/np.sum(v*v,axis=1)[:,None,None]
    columns=np.asarray([[j for j in range(4) if j!=p] for p in pivot]);return H[rows[:,None,None],np.arange(4)[None,:,None],columns[:,None,:]]

class Body:
    def __init__(self,c):
        if (c['solver']['n']+1)**3>2500:raise ValueError('CPU reference limited to 2500 nodes; use offline-rim/run.py for GPU steel')
        from model import validate
        validate(c)
        if c['materials']['steel']['kind']!=1 or c['materials']['steel']['muv']!=0:raise ValueError('This path requires rate-independent J2 steel')
        self.config=c;self.material=c['materials']['steel'];self.host=mesh(c,self.material)
        self.q=self.host['q'].copy();self.v=self.host['v'].copy();self.nn=len(self.q);self.nt=len(self.host['tets']);self.ne=len(self.host['edges'])
        self.state=initial_state(4*self.nt);self.geo=arr([c['geometry'][k] for k in ['R','a','h']]);self.mat=arr([self.material[k] for k in PAR_KEYS])
        self.mass=self.host['mass'];self.damage=True
        dx=c['body']['side']/c['solver']['n'];self.diameter=c['solver']['contact_diameter_dx']*dx
        self.contact_k=c['solver']['contact_stiffness_factor']*(self.material['bulk']+4*self.material['mu']/3)*dx
        qt=self.q[self.host['tets']]
        # A fixed flat chart is used only for configurations wholly on the disk.
        # Rim experiments choose the rim atlas even when initially on the face.
        use_flat=c['body'].get('initial_mode','normal_face')=='normal_face' and abs(c['body']['center_x'])+c['body']['side']<c['geometry']['R']/2
        self.flat=np.full(self.nt,int(use_flat),dtype=np.int32)
        self.phase=arr(np.arctan2(qt[:,:,1].mean(axis=1),qt[:,:,0].mean(axis=1)))
        self.reference=np.empty((self.nt*4,3,3));self.weights=np.zeros(self.nt*4)
        self.ell=np.repeat(self.host['ell'],4)
        self.trial(self.q,self.state,initialize=True)
        # Crack-band length in the same reference metric as energy and mass.
        local_edges=np.linalg.inv(self.reference)@np.repeat(np.linalg.inv(self.host['inv']),4,axis=0)
        vertices=np.concatenate([np.zeros((4*self.nt,1,3)),local_edges.transpose(0,2,1)],axis=1)
        areas=[]
        for omitted in range(4):
            face=vertices[:,[j for j in range(4) if j!=omitted]]
            areas.append(.5*np.linalg.norm(np.cross(face[:,1]-face[:,0],face[:,2]-face[:,0]),axis=1))
        self.ell=arr(.5*np.abs(np.linalg.det(local_edges))/np.max(areas,axis=0))
        # Consistent reference-volume quadrature, then row-sum lumping.
        bary=np.full((4,4),.1381966011250105);np.fill_diagonal(bary,.5854101966249685)
        nodalmass=self.material['rho']*np.einsum('tg,gi->ti',self.weights.reshape(self.nt,4),bary)
        self.mass=np.zeros(self.nn);np.add.at(self.mass,self.host['tets'].ravel(),nodalmass.ravel())

    def trial(self,q,old,initialize=False):
        q=arr(q);old=arr(old);next=np.empty_like(old);force=np.empty_like(q);diag=np.empty((4*self.nt,8));strain=np.empty((self.nt,4,6,4,4));h=self.host
        code=lib.evaluate_fem(self.nn,self.nt,ptr(q),iptr(h['tets']),ptr(h['inv']),ptr(h['vol']),ptr(self.ell),
            ptr(old),ptr(next),ptr(self.geo),ptr(self.mat),int(self.damage),int(initialize),iptr(self.flat),ptr(self.phase),ptr(self.reference),ptr(self.weights),ptr(force),ptr(diag),ptr(strain))
        if code:raise ValueError(f'Invalid steel trial, code {code}; no clipping, erosion fallback or timestep retry')
        contact=0.
        if self.config['solver']['contact']:
            pairs=cKDTree(q).query_pairs(self.diameter,output_type='ndarray')
            if len(pairs):
                a,b=pairs.T;delta=q[a]-q[b];distance=np.linalg.norm(delta,axis=1)
                if np.any(distance==0):raise ValueError('Coincident contact points')
                gap=self.diameter-distance;f=delta*(self.contact_k*gap/distance)[:,None]
                np.add.at(force,a,f);np.add.at(force,b,-f);contact=float(.5*self.contact_k*np.sum(gap*gap))
        return dict(force=force,state=next,diag=diag,strain=strain,contact_J=contact)
