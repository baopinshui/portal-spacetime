"""Packed free-face reductions for the two-solid solver.

The CUDA face buffer stores symmetric strains (xx,xy,xz,yy,yz,zz).
Only solver coefficients C are diagonal. The general, independent matrix
implementation in face_stability evaluates the final candidates and events.
"""
import math
import numpy as np
from numba import njit, prange
if __package__:
    from . import face_stability as fs
else:
    import face_stability as fs

_TRI = np.triu_indices(3)


@njit(inline='always', error_model='numpy')
def _impedance(s,t,p,m):
    """Scalar specialization of face_stability._minimum, same four Newton steps."""
    q=(s/m)*(t/m)
    u=math.sqrt(1.+m/p)
    lo,hi=m/t,m/s
    d=lo
    if s<t:
        x=1.+hi
        r=u/math.sqrt(x)
        if q<=(2./(x*x))*((2.+r)/((1.+r)*(1.+r))):
            d=hi
        else:
            x=1.+lo
            r=u/math.sqrt(x)
            if q<(2./(x*x))*((2.+r)/((1.+r)*(1.+r))):
                lq=math.log(q)
                lu=math.log(u)
                v=min((math.log(4.)-lq)/4.,(math.log(2.)-lq-lu)/3.)
                for _ in range(4):
                    r=math.exp(lu-v)
                    F=lq+4.*v-math.log(2.)-math.log(2.+r)+2.*math.log1p(r)
                    v-=F/(3.+2./((1.+r)*(2.+r)))
                d=min(hi,max(lo,math.expm1(2.*v)))
    return m*(q*d-1.+4./(1.+d+math.sqrt(1.+d)*u))


@njit(parallel=True, cache=not __package__, nogil=True, error_model='numpy')
def _candidates(data,axis,offset,width,coeff):
    """Three witness indices per phase, bank and tangent. No shared reductions."""
    nz=data.shape[2]
    result=np.empty((len(coeff),3),np.int64)
    for row in prange(len(coeff)):
        face=row//(width-2)
        phase=face//2
        border=offset+(face%2)*width+1+row%(width-2)
        cn,ct,cz=coeff[row,axis],coeff[row,1-axis],coeff[row,2]
        sn,st,sz=math.sqrt(cn),math.sqrt(ct),math.sqrt(cz)
        min_eta=min_z=math.inf
        max_t=-1.
        ie=iz=it=-1
        # If the diagonal law is invalid, defer validation to the original
        # matrix path. No exceptional arithmetic is accepted as a witness.
        uncertain=not (min(cn,ct,cz)>0. and math.isfinite(cn+ct+cz))
        for i in range(4*nz):
            v=data[phase,border,i//4,i%4]
            nn,nt,nz0,tt,tz,zz=v[0],v[1],v[2],v[3],v[4],v[5]
            if axis==1:
                nn,tt=tt,nn
                nz0,tz=tz,nz0
            # Cholesky factor of B in normal, tangent, ring order.
            a=math.sqrt(nn)
            b,c=nt/a,nz0/a
            d=math.sqrt(tt-b*b)
            e=(tz-b*c)/d
            f=math.sqrt(zz-c*c-e*e)
            # Spectrum of L_tt^T diag(ct,cz) L_tt.
            X=(d*ct)*d+(e*cz)*e
            Y=(f*cz)*f
            Z=(e*cz)*f
            tr=X+Y
            t=.5*(tr+math.hypot(X-Y,2.*Z))
            det=d*f
            tmp=det*st*sz
            s=tmp*tmp/t
            if s>t:s,t=t,s
            ratio=3.*((det/sn)*(det/sn))
            p=tr/(1.+ratio)
            m=ratio*p
            eta=min(s,p)/m
            z=_impedance(s,t,p,m)
            # B norm of (CB-pressure I)e_n in the same Cholesky basis.
            detroot=a*d*f
            pressure=.5*(nn*cn+tt*ct+zz*cz-3.*(detroot*detroot))
            v0,v1,v2=cn*nn-pressure,ct*nt,cz*nz0
            t0=a*v0+b*v1+c*v2
            t1=d*v1+e*v2
            t2=f*v2
            traction=math.sqrt(t0*t0+t1*t1+t2*t2)/a
            # These tests only select additional candidates. Evaluate the
            # whole row via fs.evaluate whenever sign or SPD is ill resolved.
            if (not math.isfinite(eta+z+traction) or not (min(a,d,f)>0.)
                    or min(d*d,f*f)<1.e-8*max(nn,tt,zz)
                    or abs(z)<1.e-8*max(t,m,p)):
                uncertain=True
            if eta<min_eta:min_eta,ie=eta,i
            if z<min_z:min_z,iz=z,i
            if traction>max_t:max_t,it=traction,i
        result[row,0]=-1 if uncertain else ie
        result[row,1]=iz
        result[row,2]=it
    return result


def _unpack(v):
    v=v.reshape(-1,6)
    b=np.empty((len(v),3,3))
    b[:,_TRI[0],_TRI[1]]=v
    b[:,_TRI[1],_TRI[0]]=v
    return b


def _axis(data,ref,axis,width,offset):
    # ref is already evaluated at the *current* ALE labels. Signs, the
    # tangent order and the four quadrature slots follow elastic.cu.
    r=np.moveaxis(ref,axis,0)[[0,-1],1:-1].reshape(-1,3)
    coeff=np.ascontiguousarray((3.+np.array([1.,-1.])[:,None,None]*r[None]).reshape(-1,3))
    picked=_candidates(data,axis,offset,width,coeff)
    n=4*data.shape[2]
    rows=np.arange(len(picked))
    uncertain=picked[:,0]<0
    ids=(picked[~uncertain]+n*rows[~uncertain,None]).ravel()
    if uncertain.any():
        ids=np.concatenate((ids,(n*rows[uncertain,None]+np.arange(n)).ravel()))
    # Sorted sample indices preserve first-hit tie breaking and direction
    # metadata. Only reference results decide sign, warnings and termination.
    ids=np.unique(ids)
    ph,side,tangent,k,slot=np.unravel_index(ids,(2,2,width-2,data.shape[2],4))
    B=_unpack(data[ph,offset+side*width+tangent+1,k,slot])
    C=coeff[ids//n,:,None]*np.eye(3)
    vals=fs.evaluate(B,C,axis)
    i=int(vals['impedance'].argmin())
    z=float(vals['impedance'][i])
    event=None
    if not z>0.:
        event=dict(axis=axis,side=int(side[i]),phase=1-2*int(ph[i]),tangent=int(tangent[i])+1,
                   z=int(k[i]),slot=int(slot[i]),B=B[i].tolist(),C=C[i].tolist(),
                   **{key:float(v[i]) for key,v in vals.items()})
    return (float(vals['eta'].min()),z,float(vals['traction'].max()),event,
            bool(np.isfinite(vals['impedance']).all()))


def inspect(data,ref,*,strict):
    """Same summaries and first-axis semantics as Solver._surface."""
    mx,my=ref.shape[:2]
    # Corner slots 2,3 and the four y-face endpoints are unwritten.
    corners=fs.edge(_unpack(data[:,[0,my-1,my,2*my-1],:,:2]))
    out=dict(edge_gamma_max=float(corners['gamma'].max()),
             edge_margin_min=float(corners['margin'].min()),
             edge_deviation_max=float(corners['deviation'].max()),
             face_eta_min=np.inf,face_impedance_min=np.inf,face_traction_max=0.)
    first=None
    for axis,(width,offset) in enumerate(((my,0),(mx,2*my))):
        eta,z,traction,event,finite=_axis(data,ref,axis,width,offset)
        out['face_eta_min']=min(out['face_eta_min'],eta)
        out['face_impedance_min']=min(out['face_impedance_min'],z)
        out['face_traction_max']=max(out['face_traction_max'],traction)
        if event is not None:
            if strict or not finite:return out,event,True
            if first is None:first=event
    return out,first,False

