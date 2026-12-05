"""Independent collisionless test particles in the existing finite portal."""
import os,ctypes as C,pathlib
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent
_omp=os.add_dll_directory(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Redist\MSVC\14.42.34433\debug_nonredist\x64\Microsoft.VC143.OpenMP.LLVM')
lib=C.CDLL(str(HERE/'dust.dll'));P=C.POINTER(C.c_double)
lib.dust_advance.argtypes=[P,C.c_int,C.c_double,C.c_int,C.c_double,C.c_int];lib.dust_advance.restype=C.c_int
lib.dust_rhs.argtypes=[P,P,C.c_double]
lib.dust_diagnostic.argtypes=[P,P,C.c_int,C.c_double]
L=np.pi*.12/2
def ptr(a):return a.ctypes.data_as(P)
def initialize(n,eps,t=-6):
    axis=np.linspace(-.44,.44,n+1);Z,X=np.meshgrid(axis,axis,indexing='ij')
    ref=np.stack([X.ravel(),Z.ravel()],axis=-1)
    gamma=1/np.sqrt(1-eps*.4**2);omega=.4/3;theta=gamma*t*omega
    x=np.cos(theta)*(3+ref[:,0])-np.sin(theta)*ref[:,1]-3
    z=(-np.sin(theta)*(3+ref[:,0])-np.cos(theta)*ref[:,1])/gamma
    v=np.stack([gamma*gamma*omega*z,-omega*(3+x)],axis=-1)
    a=-.4**2/(3*(1-eps*.4**2));w=-omega/(1-eps*.4**2)
    beta=np.stack([w*z,-w*x],axis=-1);nu=2*a*x+eps*a*a*x*x
    proper=np.sqrt(1+eps*(nu-np.sum((v+beta)**2,axis=1)))
    states=np.column_stack([x,L+z-.3,(v+beta)/proper[:,None],np.zeros(len(x))])
    assert states[:,1].min()>L
    return np.ascontiguousarray(states),ref,axis
def advance(state,interval,dt,eps):
    count=max(1,int(np.ceil(interval/dt-1e-10)))
    if lib.dust_advance(ptr(state),len(state),interval/count,count,eps,8):
        raise RuntimeError('Nonfinite state or particle entered rim outside validated face chart.')
def rhs(t,y,eps):
    y=np.ascontiguousarray(y);out=np.empty(5);lib.dust_rhs(ptr(y),ptr(out),eps);return out
def diagnostic(state,eps):
    out=np.empty((len(state),2));lib.dust_diagnostic(ptr(state),ptr(out),len(state),eps);return out
def outgoing_velocity(state,eps):
    return state[:,2:4]/np.sqrt(1+eps*np.sum(state[:,2:4]**2,axis=1))[:,None]
def coast(state,dt,eps):
    out=state.copy();e=np.sqrt(1+eps*np.sum(state[:,2:4]**2,axis=1))
    out[:,:2]+=dt*out[:,2:4]/e[:,None];out[:,4]+=dt/e;return out
def trapezoid_weights(n):
    w=np.ones(n+1);w[[0,-1]]=.5;return np.outer(w,w).ravel()/n**2
