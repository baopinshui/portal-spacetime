"""CPU reference for the near camera. Run after render_light.py --test 95 359 --width 452.

Use the same archived field, but a 4D inverse metric, all four evolving
momenta, time derivatives and classical RK4, with two step sizes. GPU
rendering eliminates p_tau analytically and uses only spatial derivatives.
No new rendering is performed by this check.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from render_cone import LO, NZ, slim
from render_film import KNOTS, T, axes, extend, rv
import geometry


AZIMUTH = np.arange(LO,LO+NZ)*(2*np.pi*rv.D/128)
TRIU = np.triu_indices(4)
SYMMETRIC = np.zeros((4,4),int)
SYMMETRIC[TRIU] = SYMMETRIC[TRIU[::-1]] = np.arange(10)
OUT = Path(__file__).resolve().parent/"logs"/"full_04"/"ray_check.json"


def hermite(s,h):
    t = 1-s
    return np.array([[(1+2*s)*t*t,h*s*t*t,(1+2*t)*s*s,-h*s*s*t],
                     [-6*s*t/h,t*(1-3*s),6*s*t/h,s*(3*s-2)]])


def stencil(axis,u):
    k = axis.searchsorted(u,side="right")-1
    if (k<1).any() or (k>=len(axis)-2).any():
        raise ValueError("outside numerical stencil")
    ix = k[:,None]+np.arange(-1,3)
    l,h,r = np.diff(axis[ix],axis=1).T
    wh,dh = hermite((u-axis[k])/h,h)
    # Hermite endpoint slopes from local quadratic interpolants.
    wl = np.stack([-h/(l*(l+h)),1/l-1/h,l/(h*(l+h)),np.zeros_like(h)])
    wr = np.stack([np.zeros_like(h),-r/(h*(h+r)),1/h-1/r,h/(r*(h+r))])
    def combine(w):
        z = wl*w[1]+wr*w[3]
        z[1] += w[0]
        z[2] += w[2]
        return z.T
    return ix,combine(wh),combine(dh)


class Slab:
    def __init__(self,k,lo,hi):
        self.xy = axes(k)
        self.lo = extend(lo,k)
        self.hi = hi
        self.origin = KNOTS[k-1]
        self.duration = KNOTS[k]-self.origin

    def metric(self,t,q):
        g,d = geometry.metric(q[:,0],q[:,1],rv.D)
        g = g.transpose(2,0,1)
        dg = np.zeros((len(q),4,4,4))
        dg[:,1:3] = d.transpose(3,0,1,2)
        ok = np.ones(len(q),bool)
        for j,axis in enumerate(self.xy):
            ok &= (q[:,j]>=axis[1]) & (q[:,j]<axis[-2])
        if not ok.any():
            return g,dg
        (i,x,dx),(j,y,dy),(k,z,dz) = [
            stencil(axis,v) for axis,v in zip((*self.xy,AZIMUTH),q[ok].T)]
        cube = i[:,:,None,None],j[:,None,:,None],k[:,None,None,:]
        # Time and spatial derivatives are evaluated as derivatives of
        # the same field, including the Hermite time derivative.
        field = np.concatenate([self.lo[cube],self.hi[cube]],axis=-1)
        field = field.reshape(len(i),64,4,10)
        w,dw = hermite((t-self.origin)/self.duration,self.duration)
        def product(a,b,c):
            return (a[:,:,None,None]*b[:,None,:,None]*c[:,None,None,:]).reshape(len(i),64)
        v = np.stack([product(x,y,z),product(dx,y,z),product(x,dy,z),product(x,y,dz)],axis=1)
        values = (v@field.reshape(len(i),64,-1)).reshape(len(i),4,4,10)
        at = np.einsum("naij,i->naj",values,w)
        g[ok] += at[:,0][:,SYMMETRIC]
        dg[ok,0] += (dw@values[:,0])[:,SYMMETRIC]
        dg[ok,1:] += at[:,1:][:,:,SYMMETRIC]
        return g,dg

    def rhs(self,t,r):
        g,dg = self.metric(t,r[:,:3])
        p = r[:,3:]
        v = np.linalg.solve(g,p[...,None])[...,0]
        if (v[:,0]>=0).any():
            raise ArithmeticError("expected past-directed null tangent")
        dp = .5*np.einsum("ndij,ni,nj->nd",dg,v,v)
        residual = np.abs((v*p).sum(1))/np.abs(v[:,0])**2
        return np.column_stack([v[:,1:],dp])/v[:,0,None],residual

    def rk4(self,r,t,n):
        dt = (self.origin-t)/n
        err = np.zeros(len(r))
        for j in range(n):
            u = t+j*dt
            a,e = self.rhs(u,r)
            b,_ = self.rhs(u+dt/2,r+a*(dt/2))
            c,_ = self.rhs(u+dt/2,r+b*(dt/2))
            d,_ = self.rhs(u+dt,r+c*dt)
            r = r+dt*(a+2*b+2*c+d)/6
            err = np.maximum(err,e)
        return r,err


def init(slab,t,w,h,pixels):
    q,K,axes,f = rv.view(2,w,h)
    g = slab.metric(t,q[None,:])[0][0]
    E = np.sqrt(-g[0,0])
    m = g[1:,1:]+np.outer(g[0,1:],g[0,1:])/E**2
    L = np.linalg.cholesky(K.T@m@K)
    i,j = pixels.T
    n = np.stack([i+.5-400*w/905,h*.5+27.5*w/905-j-.5,np.full(len(i),f)])
    n /= np.linalg.norm(n,axis=0)
    p = (m@K@np.linalg.solve(L.T,axes@n)).T-g[0,1:]/E
    return np.column_stack([np.tile(q,(len(i),1)),np.full(len(i),E),p])


def normalize(r):
    q,p = r[:,:3],r[:,4:]
    gamma = geometry.metric(q[:,0],q[:,1],rv.D)[0][1:,1:].transpose(2,0,1)
    inv = np.linalg.inv(gamma)
    mag = np.sqrt(np.einsum("ni,nij,nj->n",p,inv,p))
    return np.column_stack([q,p/mag[:,None]]),gamma,inv


def frequency(slab,r):
    # p_mu is past-directed. The observer at rest in the coordinates sees
    # p_mu U^mu = p_0/sqrt(-g00). Camera rays start with unit frequency.
    g = slab.metric(0.,r[:,:3])[0]
    if (g[:,0,0]>=0).any() or (r[:,3]<=0).any():
        raise ArithmeticError("non-timelike source or nonpositive frequency")
    return np.sqrt(-g[:,0,0])/r[:,3]


def check_frequency(data):
    raw = np.load(rv.WORK/f"null_{data['index']}_2_D.npy")
    if list(raw.shape[::-1])!=data["shape"]:
        raise ValueError("unexpected frequency image dimensions")
    rays = np.asarray(data["rays"])
    i,j = rays[:,:2].T.astype(int)
    D = raw[j,i].astype(np.float64)
    if (D<=0.).any() or not np.isfinite(D).all():
        raise ArithmeticError("invalid GPU frequency")
    error = np.abs(D-rays[:,7])
    data.update(max_gpu_D=error.max(),median_gpu_D=np.median(error),
                columns=data["columns"][:9]+["gpu_D","gpu_abs_dD"],
                rays=np.column_stack([rays[:,:9],D,error]).tolist())


def check(index,n):
    raw = np.load(rv.WORK/f"null_{index}_2.npy")
    H,W = raw.shape[:2]
    points = np.array([(int(a*W),int(b*H)) for b in [.10,.39,.48,.65,.91]
                      for a in [.08,.36,.44,.57,.89]])
    i,j = points.T
    reached = raw[j,i,7].view(np.int32)==0
    points = points[reached]
    gpu = raw[j[reached],i[reached],:6].astype(np.float64)
    t = T[index]
    kmax = np.searchsorted(KNOTS,t)
    hi = slim(kmax)
    drift = np.zeros(len(points))
    for k in range(kmax,0,-1):
        lo = slim(k-1)
        slab = Slab(k,lo,hi)
        if k==kmax:
            coarse = fine = init(slab,t,W,H,points)
        coarse,_ = slab.rk4(coarse,t,n)
        fine,d = slab.rk4(fine,t,n*2)
        drift = np.maximum(drift,d)
        t = slab.origin
        hi = lo
        if k%40==0:
            print(index,"remaining",k,flush=True)
    drift = np.maximum(drift,slab.rhs(0.,fine)[1])
    ref,g,inv = normalize(fine)
    def errors(test):
        dq,dp = (test-ref)[:,:3],(test-ref)[:,3:]
        return np.column_stack([rv.h*np.sqrt(np.einsum("ni,nij,nj->n",dq,g,dq)),
                                np.sqrt(np.einsum("ni,nij,nj->n",dp,inv,dp))])
    e = errors(gpu)
    trunc = errors(normalize(coarse)[0])
    D = frequency(slab,fine)
    trunc_D = np.abs(D-frequency(slab,coarse))
    if not np.isfinite(np.column_stack([e,trunc,drift])).all():
        raise ArithmeticError("invalid comparison")
    return dict(index=index,t=float(T[index]*rv.h),shape=[W,H],compared=len(points),
                hit_scene_before_origin=int((~reached).sum()),max_residual=drift.max(),
                max_gpu=e.max(axis=0).tolist(),median_gpu=np.median(e,axis=0).tolist(),
                max_rk4=trunc.max(axis=0).tolist(),
                range_D=[D.min(),D.max()],max_rk4_D=trunc_D.max(),
                columns=["i","j","gpu_dq","gpu_dp","rk4_dq","rk4_dp","residual","ref_D","rk4_abs_dD"],
                rays=np.column_stack([points,e,trunc,drift,D,trunc_D]).tolist())


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("frames",type=int,nargs="*",default=[95,359])
    p.add_argument("--substeps",type=int,default=8)
    a = p.parse_args()
    if a.substeps<1 or any(index<=0 or index>=len(T) for index in a.frames):
        p.error("expected positive number of substeps and nonzero frame indices in range")
    report = dict(
        reference="CPU FP64 RK4 full 4-covectors vs GPU FP32 null mass-shell Kutta3",
        substeps_per_archive_interval=[a.substeps,2*a.substeps],
        comparison="tau=0, prior to static continuation. Both use the same FP32 metric snapshots.",
        norms="dq = h ||delta q||_gamma in m, dp = ||delta unit p||_gamma^-1 in a common chart, using the static metric at the finer reference endpoint. No parallel transport.",
        D="nu_obs/nu_em = sqrt(-g00)/p_0 at tau=0 for unit initial camera frequency. Absolute differences.",
        residual="maximum |p_mu k^mu|/(k^0)^2 at fine reference nodes",
        frames=[])
    for frame in a.frames:
        data = check(frame,a.substeps)
        check_frequency(data)
        report["frames"].append(data)
        print({k:v for k,v in data.items() if k!="rays"},flush=True)
    OUT.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf8")
