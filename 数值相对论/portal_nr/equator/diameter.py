"""Stadium coordinates on the spatial plane phi=56.25/236.25 degrees."""
import numpy as np
from scipy.interpolate import RectBivariateSpline
from section import HERE,L,H,D,metric,_face,_solve_face,json
from ring import norm,dot,unit

ANGLE=84*np.pi/64
# p increases around the right cap, along the top bank to the left cap,
# then back through the lower bank. X on the straight banks is signed.
CAP=np.pi
PER=2*CAP+4*D


def outside(spec,values,U,Z,bank):
    # Axis crossing in the two Cartesian sheets. Choose sheet separately
    # at each interpolation node, keeping the two banks distinct at Z=0.
    c,s=np.cos(ANGLE),np.sin(ANGLE)
    xyz=np.stack([U*c,U*s,Z],axis=1)
    out=np.zeros((len(U),6))
    if not spec:return out[:,0],out[:,1],out[:,2]
    n=spec['n']
    for key,m,offset in [('fine',2*n,len(spec['base'])*n**3),('base',n,0)]:
        ids=np.array(spec[key],int)
        low=ids.min(0)-1
        table=np.full(ids.max(0)-low+2,-1)
        table[tuple((ids-low).T)]=np.arange(len(ids))
        step=spec['h']*n/m
        pos=xyz/step-.5
        a=np.floor(pos).astype(int)
        q=pos-a
        tmp=np.zeros_like(out)
        valid=np.ones(len(U),bool)
        for b in np.ndindex(2,2,2):
            index=a+b
            sh=(index[:,2]<0)^(bank<0)
            blk=table[tuple((np.column_stack([sh,index//m])-low).T)]
            valid&=blk>=0
            idx=offset+blk*m**3+(index%m)@np.array([m*m,m,1])
            tmp+=values[:,idx].T*np.prod(np.where(b,q,1-q),axis=1)[:,None]
        if key=='fine':
            out[valid]=tmp[valid]
            miss=~valid
            if not miss.any():break
        else:
            assert valid.all()
            out[miss]=tmp[miss]
    a,b,d,e,f,g=out.T
    return a*c*c+2*b*c*s+e*s*s,d*c+f*s,g


class Cut:
    def __init__(self,n):
        d=np.load(HERE/f'plane_{n}.npz')
        self.n=n
        self.t=float(d['t'])
        self.run=str(d['run'])
        self.x,self.y=d['x'],d['y']
        self.atlas=json.loads(str(d['meta']))
        self.ex=d['external']
        a=d['cuts']
        self.g={}
        for sign,k in [(-1,20),(1,84)]:
            loc=list(d['channels']).index(k)
            self.g[sign]=[RectBivariateSpline(self.x,self.y,v) for v in a[:,:,:,loc]]
    def cap(self,x,y,side):
        X,Y=np.broadcast_arrays(x,y)
        a,b,c=metric(X,Y,D)[0][[1,1,2],[1,2,2]]
        if self.n:
            for e,s in zip((a,b,c),self.g[side]):e+=s.ev(X,Y)
        return a,side*b,c

    def straight(self,x,u,bank):
        # Coordinates (x=A, u=signed diameter). The global Cartesian
        # longitudinal coordinate Z is bank*x. Return components (x,p).
        X,U=np.broadcast_arrays(x,u)
        shape=X.shape
        X,U=X.ravel(),U.ravel()
        Y=D-abs(U)
        a,b,c=np.ones_like(X),np.zeros_like(X),np.ones_like(X)
        if not self.n:return a.reshape(shape),b.reshape(shape),c.reshape(shape)
        outside_mask=np.hypot(X,Y)>=4
        if outside_mask.any():
            j=outside_mask
            uu,uz,zz=outside(self.atlas,self.ex,U[j],bank*X[j],bank)
            a[j]+=zz
            b[j]-=uz
            c[j]+=uu
        for sign in [-1,1]:
            j=(~outside_mask)&(U*sign>0)
            if not j.any():continue
            l,t=X[j].copy(),np.zeros(j.sum())
            inner=Y[j]>0
            l[inner],t[inner]=_solve_face(abs(X[j][inner]),Y[j][inner])
            l[inner]*=np.sign(X[j][inner])
            A,B,Ax,At,Bx,Bt=_face(l,t)
            assert max(abs(A-X[j]).max(),abs(B-Y[j]).max())<1e-11
            det=Ax*Bt-At*Bx
            xx,xy=Bt/det,-Bx*bank/det
            ux,uy=-At*sign*bank/det,Ax*sign/det
            aa,ab,bb=[s.ev(l,bank*(L+t)) for s in self.g[sign]]
            a[j]+=aa*xx*xx+2*ab*xx*xy+bb*xy*xy
            b[j]+=aa*xx*ux+ab*(ux*xy+xx*uy)+bb*xy*uy
            c[j]+=aa*ux*ux+2*ab*ux*uy+bb*uy*uy
        return a.reshape(shape),b.reshape(shape),c.reshape(shape)

    def fields(self,x,ncap,nside):
        fields=[]
        for sign in [1,-1]:
            fields.append(self.cap(x[:,None],sign*np.linspace(-L,L,ncap+1)[None,:],sign))
            fields.append(self.straight(x[:,None],sign*np.linspace(D,-D,nside+1)[None,:],sign))
        return [np.stack(m,axis=-1)*H**2 for m in fields]
