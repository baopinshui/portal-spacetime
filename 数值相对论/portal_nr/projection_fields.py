"""ADM correction of the GH fields in one patch, all quantities in chart units."""
import numpy as np
from numba import njit,prange
if __package__:from . import geometry
else:import geometry

_I=np.array([0,0,0,1,1,2])
_J=np.array([0,1,2,1,2,2])


def _axis(x):
    hm,hp=np.diff(x)[:-1],np.diff(x)[1:]
    w=np.zeros((len(x),2))
    w[1:-1,0]=hp/((hm+hp)*hm)
    w[1:-1,1]=hm/((hm+hp)*hp)
    return w


class Patch:
    """Input U always padded; constraints and elliptic RHS in site order."""
    def __init__(self,q,atlas,idx):
        if idx==0:
            g,dg=geometry.metric(q.x[:,None],q.y[None,:],q.D)
            bg=g[_I+1,_J+1].reshape(6,-1)
            grad=np.ascontiguousarray(dg[:,_I+1,_J+1]).reshape(2,6,-1)
            vol=np.outer(np.gradient(q.x),np.gradient(q.y))*q.dz*atlas.collar_owned
            self.active=atlas.collar_active.ravel()
            self.sites=np.empty(0,np.int32)
            steps=(q.ny,q.c.nz,_axis(q.x),_axis(q.y),q.dz)
        else:
            l=atlas.levels[idx-1]
            bg=np.array([[1.],[0.],[0.],[1.],[0.],[1.]])
            grad=np.zeros((2,6,1))
            vol=np.array([l.h**3])
            self.active=atlas.active[idx-1]
            self.sites=atlas.sites[idx-1]
            weight=np.full((1,2),.5/l.h)
            steps=(l.w,0,weight,weight,l.h)
        self.geometry=(self.sites,bg,grad,*steps)
        self.vol=vol.ravel()

    def measure(self,u,r,c,prepare):
        a=np.empty((3,r.shape[1] if prepare else 0))
        values=_measure(u,r,c,self.vol,a,*self.geometry[:2],self.geometry[4])
        if not np.isfinite(values).all():raise FloatingPointError('invalid projection norm')
        return values,a

    def apply(self,u,f,amount):
        _velocity(u,f,amount,self.active,*self.geometry)
        _metric(u,f,amount,self.active,*self.geometry[:2],self.geometry[4])

    def scales(self,u,f):
        return _scales(u,f,self.active,*self.geometry[:2],self.geometry[4])

    def fix_gauge(self,u,c):
        _gauge(u,c,self.active,*self.geometry[:2],self.geometry[4])


@njit(inline='always',cache=not __package__)
def _adm(u,bg,p,row):
    x,y,z=u[4,p]+bg[0,row],u[5,p]+bg[1,row],u[6,p]+bg[2,row]
    b,c,d=u[7,p]+bg[3,row],u[8,p]+bg[4,row],u[9,p]+bg[5,row]
    a1,a2,a3=b*d-c*c,z*c-y*d,y*c-z*b
    a4,a5,a6=x*d-z*z,z*y-x*c,x*b-y*y
    det=x*a1+y*a2+z*a3
    i,j,k,l,m,n=a1/det,a2/det,a3/det,a4/det,a5/det,a6/det
    X,Y,Z=u[1,p],u[2,p],u[3,p]
    bx,by,bz=i*X+j*Y+k*Z,j*X+l*Y+m*Z,k*X+m*Y+n*Z
    sh=X*bx+Y*by+Z*bz
    return det,1.-u[0,p]+sh,sh,bx,by,bz,i,j,k,l,m,n


@njit(parallel=True,nogil=True,cache=not __package__)
def _measure(u,r,c,vol,a,sites,bg,nz):
    """Physical quadrature of H²+|S|². Reuse R for (H,S^i) in the solve."""
    H2=M2=C2=V=coord=count=peak=0.
    for t in prange(r.shape[1]):
        p=np.int64(t) if nz else sites[t]
        row=p//nz if nz else 0
        if nz and not vol[row] and a.shape[1]==0:continue
        det,alpha2,sh,bx,by,bz,i,j,k,l,m,n=_adm(u,bg,p,row)
        dv=vol[row]*np.sqrt(det)
        x,y,z=r[1,t],r[2,t],r[3,t]
        h=r[0,t]-bx*x-by*y-bz*z
        X,Y,Z=i*x+j*y+k*z,j*x+l*y+m*z,k*x+m*y+n*z
        H2+=dv*h*h
        M2+=dv*alpha2*(X*x+Y*y+Z*z)
        V+=dv
        if dv>0:
            coord+=r[0,t]**2+x*x+y*y+z*z
            count+=1.
            peak=max(peak,np.sqrt(h*h+alpha2*(X*x+Y*y+Z*z)))
        x,y,z=c[1,t],c[2,t],c[3,t]
        C2+=dv*((c[0,t]-bx*x-by*y-bz*z)**2/alpha2+i*x*x+l*y*y+n*z*z+
                2*(j*x*y+k*x*z+m*y*z))
        if a.shape[1]:
            a[0,t],a[1,t],a[2,t]=i,l,n
            alpha=np.sqrt(alpha2)
            r[0,t],r[1,t],r[2,t],r[3,t]=h,alpha*X,alpha*Y,alpha*Z
    return H2,M2,C2,V,coord,count,peak


@njit(inline='always',cache=not __package__)
def _deriv(field,m,p,lo,hi,a,b):
    return a*(field[m,p]-field[m,lo])+b*(field[m,hi]-field[m,p])


@njit(parallel=True,cache=not __package__,nogil=True)
def _velocity(u,f,amount,active,sites,bg,grad,ny,nz,xw,yw,dz):
    # Keep g frozen across threads. No spatial derivatives of v enter this
    # transformation. Lie_W gamma contains *analytic* reference derivatives.
    N=u.shape[1] if nz else len(sites)
    for t in prange(N):
        p=np.int64(t) if nz else sites[t]
        if not active[p]:continue
        row=p//nz if nz else 0
        det,alpha2,sh,bx,by,bz,A,B,C,D,E,F=_adm(u,bg,p,row)
        sy=nz if nz else ny
        sx=ny*sy
        ii,jj=row//ny,row%ny
        k=p%nz if nz else 0
        km=p+nz-1 if nz and k==0 else p-1
        kp=p-nz+1 if nz and k==nz-1 else p+1
        d=np.empty((3,4))
        g=np.empty((3,3))
        L=np.empty(6)
        for m in range(4):
            d[0,m]=_deriv(f,m,p,p-sx,p+sx,xw[ii,0],xw[ii,1])
            d[1,m]=_deriv(f,m,p,p-sy,p+sy,yw[jj,0],yw[jj,1])
            d[2,m]=(f[m,kp]-f[m,km])*(.5/dz)
        for s in range(6):
            i,j=_I[s],_J[s]
            g[i,j]=g[j,i]=u[4+s,p]+bg[s,row]
        for s in range(6):
            i,j=_I[s],_J[s]
            m=s+4
            X=grad[0,s,row]+_deriv(u,m,p,p-sx,p+sx,xw[ii,0],xw[ii,1])
            Y=grad[1,s,row]+_deriv(u,m,p,p-sy,p+sy,yw[jj,0],yw[jj,1])
            Z=(u[m,kp]-u[m,km])*(.5/dz)
            v=f[1,p]*X+f[2,p]*Y+f[3,p]*Z
            for a in range(3):v+=g[i,a]*d[j,1+a]+g[j,a]*d[i,1+a]
            L[s]=v
        div=.5*(A*L[0]+D*L[3]+F*L[5])+B*L[1]+C*L[2]+E*L[4]
        adv=amount*(bx*d[0,0]+by*d[1,0]+bz*d[2,0])
        e=np.exp(amount*f[0,p])
        for s in range(6):
            gamma=g[_I[s],_J[s]]
            u[14+s,p]=e*(u[14+s,p]+adv*gamma)-2*np.sqrt(alpha2)*amount*(L[s]-.5*gamma*div)


@njit(parallel=True,nogil=True,cache=not __package__)
def _scales(u,f,active,sites,bg,nz):
    """Physical metric change per unit relaxation and prior speed, component sup norms."""
    change_rate=speed=0.
    N=u.shape[1] if nz else len(sites)
    for t in prange(N):
        p=np.int64(t) if nz else sites[t]
        if not active[p]:continue
        row=p//nz if nz else 0
        scale=abs(_adm(u,bg,p,row)[2])
        for k in range(1,4):scale=max(scale,abs(u[k,p]))
        for k in range(6):scale=max(scale,abs(u[k+4,p]+bg[k,row]))
        change_rate=max(change_rate,abs(f[0,p])*scale)
        for k in range(10):speed=max(speed,abs(u[k+10,p]))
    return change_rate,speed


@njit(parallel=True,nogil=True,cache=not __package__)
def _metric(u,f,amount,active,sites,bg,nz):
    N=u.shape[1] if nz else len(sites)
    for t in prange(N):
        p=np.int64(t) if nz else sites[t]
        if not active[p]:continue
        row=p//nz if nz else 0
        # Keep alpha and beta^i fixed, including in a non-timelike t threading.
        ds=np.expm1(amount*f[0,p])
        u[0,p]+=ds*_adm(u,bg,p,row)[2]
        for s in range(1,4):u[s,p]+=ds*u[s,p]
        for s in range(6):u[s+4,p]+=ds*(u[s+4,p]+bg[s,row])


@njit(parallel=True,nogil=True,cache=not __package__)
def _gauge(u,c,active,sites,bg,nz):
    # After the spatial update, C_0 and C_i respond with coefficients
    # g^00/2 and g^00. Neither velocity affects the Einstein constraints.
    for t in prange(c.shape[1]):
        p=np.int64(t) if nz else sites[t]
        if not active[p]:continue
        row=p//nz if nz else 0
        alpha2=_adm(u,bg,p,row)[1]
        u[10,p]+=2*alpha2*c[0,t]
        for m in range(1,4):u[10+m,p]+=alpha2*c[m,t]


@njit(parallel=True,nogil=True,cache=not __package__)
def change(original,current,sites,dt):
    dg=dv=mid=vmax=0.
    n=len(sites) if len(sites) else original.shape[1]
    for t in prange(n):
        p=sites[t] if len(sites) else np.int64(t)
        for k in range(10):
            x=current[k,p]-original[k,p]
            y=current[k+10,p]-original[k+10,p]
            dg=max(dg,abs(x))
            dv=max(dv,abs(y))
            mid=max(mid,abs(1.5*x/dt-.25*y))
            vmax=max(vmax,abs(original[k+10,p]))
    return dg,dv,mid,vmax
