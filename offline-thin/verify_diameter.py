"""Independent checks of triangular clipping and the prescribed-rate momentum drift."""
import json
import numpy as np
from cuda_backend import cp, device_source


KERNEL = r'''
extern "C" __global__ void check_area(const double* coords,double* out,int n){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i>=n)return;
    Dual f=triangle_fraction(coords+3*i);out[4*i]=f.val;
    for(int j=0;j<3;j++)out[4*i+1+j]=f.d[j];
}
extern "C" __global__ void check_drift(double* out){
    const bool exit=threadIdx.x==1;Material par;par.eps=1;
    M F=ident(),Z=ident(),Fd{},Zd{};F(2,2)=-.98;F(0,2)=.17;
    Z(2,2)=1.09;Z(0,0)=.97;Z(0,2)=Z(2,0)=.03;
    Fd(0,2)=.08;Fd(2,2)=.02;Zd(1,1)=.04;Zd(2,2)=-.071;
    V q={{.31,0,.002}},v={{.03,0,-.4}};const double heat=.009,hd=.013,h=1.e-5;
    Eval actual=evaluate(F,Fd,q,v,Z,heat,par,exit,.4,3,0,&Zd,hd);
    V hi=evaluate(F+Fd*h,Fd,q+v*h,v,Z+Zd*h,heat+hd*h,par,exit,.4,3,0).momentum;
    V lo=evaluate(F-Fd*h,Fd,q-v*h,v,Z-Zd*h,heat-hd*h,par,exit,.4,3,0).momentum;
    for(int j=0;j<3;j++)out[3*threadIdx.x+j]=actual.drift[j]-(hi[j]-lo[j])/(2*h);
}
'''


def polygon_area(s):
    vertices=np.array([[0.,0.],[1.,0.],[0.,1.]])
    kept=[]
    for j,p in enumerate(vertices):
        k=(j+1)%3
        if s[j]>0:kept.append(p)
        if (s[j]>0)!=(s[k]>0):
            kept.append(p+(vertices[k]-p)*s[j]/(s[j]-s[k]))
    if len(kept)<3:return 0.
    p=np.array(kept)
    return abs(np.dot(p[:,0],np.roll(p[:,1],-1))-np.dot(p[:,1],np.roll(p[:,0],-1)))


if __name__=="__main__":
    rng=np.random.default_rng(46)
    s=rng.uniform(-1,1,(160,3))
    s=s[np.min(abs(s),axis=1)>.025]
    states=np.vstack((s,[[0.,0.,1.],[0.,0.,-1.],[1.,-1.,0.],[1.,1.,-1.],[0.,0.,0.]]))
    mod=cp.RawModule(code=device_source(1.,.4,3.,3)+KERNEL,options=("--std=c++17","--fmad=false"))
    out=cp.empty((len(states),4),"d")
    mod.get_function("check_area")(((len(states)+63)//64,),(64,),(cp.asarray(states),out,np.int32(len(states))))
    area,gradient=out.get()[:,0],out.get()[:len(s),1:]
    area_error=max(abs(value-polygon_area(a)) for value,a in zip(area,states))
    h=1e-6
    expected=np.array([[(polygon_area(x+d*h)-polygon_area(x-d*h))/(2*h) for d in np.eye(3)] for x in s])
    gradient_error=float(abs(expected-gradient).max())
    drift=cp.empty(6,"d")
    mod.get_function("check_drift")((1,),(2,),(drift,))
    drift_error=float(abs(drift).max())
    assert area_error<1e-14 and gradient_error<1e-8 and drift_error<2e-10
    print(json.dumps(dict(triangles=len(states),area_error=area_error,
                          derivative_error=gradient_error,momentum_drift_error=drift_error)))
