"""CPU reference entry points for small validation cases only."""
import ctypes as C
import numpy as np
from model import HERE,PAR_KEYS,NS
lib=C.CDLL(str(HERE/'rim_cpu.dll'))
P=C.POINTER(C.c_double)
def ptr(a):return a.ctypes.data_as(P)
def arr(x):return np.ascontiguousarray(x,dtype=np.float64)
for name,signature in {
    'edge_cpu':[P,P,P,P], 'drift_cpu':[P,P,P,C.c_double,C.c_int],
    'project_cpu':[P,P], 'surface_cpu':[P,P,P,P],
    'material_cpu':[P,P,P,C.c_double,C.c_double,C.c_int,P]}.items():
    getattr(lib,name).argtypes=signature;getattr(lib,name).restype=None
def geometry(g):return arr([g[k] for k in ['R','a','h']])
def edge(a,b,g):
    a,b,g=arr(a),arr(b),geometry(g);out=np.empty(9)
    lib.edge_cpu(ptr(a),ptr(b),ptr(g),ptr(out));return out[0],out[1:]
def drift(q,v,g,dt,count):
    q,v,g=arr(q).copy(),arr(v).copy(),geometry(g)
    lib.drift_cpu(ptr(q),ptr(v),ptr(g),dt,count);return q,v
def surface(q,v,g):
    q,v,g=arr(q),arr(v),geometry(g);out=np.empty(6)
    lib.surface_cpu(ptr(q),ptr(v),ptr(g),ptr(out));return out
def project(q,g):
    q,g=arr(q).copy(),geometry(g);lib.project_cpu(ptr(q),ptr(g));return q
def initial():
    s=np.zeros(NS);s[11]=-1;return s
def material(Cmat,state,p,ell=.005,dt=0.,update=False):
    c,s,par=arr(Cmat),arr(state).copy(),arr([p[k] for k in PAR_KEYS]);out=np.empty(15)
    lib.material_cpu(ptr(c),ptr(s),ptr(par),ell,dt,int(update),ptr(out))
    if out[-1]!=1:raise ValueError('Invalid material state')
    return out,s
