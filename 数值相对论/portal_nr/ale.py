"""Conservative, intermittent material rezoning for the two elastic phases.

M = (X(A)-A, dX/dtau|A).  The label axes A are distinct from the gravity
coordinates.  No coordinate in the periodic direction is resampled.  The two
independent bodies share only the sampling labels, never a velocity or a
mass matrix.  The host calculation below runs only at an epoch boundary.
"""
import math

import numpy as np
from numba import njit

if __package__:
    from . import geometry,adm,adm_filter
    from .solver import materials
else:
    import geometry,adm,adm_filter
    from solver import materials


def labels(q):
    a=q.info.get('ale_axes',(q.rx,q.ry))
    if len(a)!=2:raise ValueError('two meridional label axes required')
    result=tuple(np.asarray(x,dtype=np.float64) for x in a)
    for axis,ref in zip(result,(q.rx,q.ry)):
        if (axis.shape!=ref.shape or axis[0]!=ref[0] or axis[-1]!=ref[-1]
                or not np.all(np.isfinite(axis)) or not np.all(np.diff(axis)>0)):
            raise ValueError('label axis must span the original body without folds')
    return result


def _widths(axis,ref,dx):
    h=np.full(len(axis)-1,dx) if np.array_equal(axis,ref) else np.diff(axis)
    lo,hi=np.r_[h[0],h],np.r_[h,h[-1]]
    return lo,hi,(lo+hi)*.5


def _coefficients(q,axes):
    x,y=axes
    xl,xr,xm=_widths(x,q.rx,q.dx)
    yl,yr,ym=_widths(y,q.ry,q.dy)
    ref=materials(q.rx,q.ry,q.D,q.dx,q.dy)
    # Preserve the undeformed quadrature of label volume, w and the three
    # stresses.  This also preserves the integrated rest energy of each body.
    # The law itself is evaluated at the new labels, never interpolated.
    if np.array_equal(x,q.rx) and np.array_equal(y,q.ry):
        c=ref
    else:
        c=materials(x,y,q.D,xm[0],ym[0])
        for i,j in ((0,-1),(-1,0),(-1,-1)):
            c[2:6,i,j]=materials(x,y,q.D,xm[i],ym[j])[2:6,i,j]
        c[6]*=(xm[:,None]/q.dx)*(ym[None,:]/q.dy)
        def features(a):
            return np.vstack((np.ones(a[6].size),a[2:6].reshape(4,-1)))
        weights=c[6].ravel()
        f=features(c)
        residual=features(ref)@ref[6].ravel()-f@weights
        fit=1+f.T@np.linalg.solve((f*weights)@f.T,residual)
        if not np.all(fit>0.):raise ValueError('nonpositive ALE quadrature')
        weights*=fit
    extra=np.stack(np.broadcast_arrays((x-q.rx)[:,None],(y-q.ry)[None,:],
         xl[:,None],yl[None,:],xr[:,None],yr[None,:],1./(xm[:,None]*ym[None,:])))
    return np.ascontiguousarray(np.concatenate((c,extra)))


def coefficients(q):
    """Columns 0:7 retain the v4 meanings, 7:14 encode offsets and widths."""
    return _coefficients(q,labels(q))


@njit(cache=True)
def _primitive(t):
    if t<=-1.:return 0.
    if t<0.:return .5*(1+t)**2
    if t<1.:return 1.-.5*(1.-t)**2
    return 1.


@njit(cache=True)
def _gather(U,g,weights,ix,nx,iy,ny,z,nz,shift):
    """Add the metric perturbation with the same periodic cubic in both paths."""
    if not (abs(shift)<=1.e8):raise ValueError('invalid material coordinates')
    k=math.floor(shift)
    iz=z+k-1
    t=shift-k
    for i in range(4):
        r=abs(t+1-i)
        weights[2,i]=1+r*r*(1.5*r-2.5) if r<1 else -.5*(r-1)*(2-r)**2
    for i in range(nx):
        for j in range(ny):
            for k in range(4):
                w=weights[0,i]*weights[1,j]*weights[2,k]
                l=0
                for a in range(4):
                    for b in range(a,4):
                        g[a,b]+=w*U[l,ix+i,iy+j,(iz+k)%nz]
                        l+=1
    for i in range(4):
        for j in range(i):g[i,j]=g[j,i]


@njit(cache=True)
def _sample(dx,offset,guard,shape,m,n,x,y,coef,U,g):
    """The uniform CUT_DUAL stencil used by solids()."""
    mx,my,nz=shape
    ij=(x,y)
    base=np.empty(2,np.int64)
    weights=np.empty((3,4))
    for axis in range(2):
        shift=(m[axis,n]+coef[7+axis,x,y])/dx[axis]
        if not (abs(shift)<=1.e8):raise ValueError('invalid material coordinates')
        k=math.floor(shift+.5)
        center=ij[axis]+k
        if not -guard[axis]<center<shape[axis]-1+guard[axis]:
            raise ValueError('material outside uniform metric guard')
        base[axis]=center+offset[axis]-1
        if base[axis]<0 or base[axis]+2>=U.shape[axis+1]:
            raise ValueError('material outside metric patch')
        lo=0. if ij[axis]==0 else -.5
        hi=0. if ij[axis]==shape[axis]-1 else .5
        t=shift-k
        for i in range(3):
            r=t+1-i
            weights[axis,i]=(_primitive(r+hi)-_primitive(r+lo))/(hi-lo)
    _gather(U,g,weights,base[0],3,base[1],3,n%nz+offset[2],nz,m[2,n]/dx[2])


@njit(cache=True)
def _rim_axis(axis,left,h,index,size,shift,lower,upper,w):
    """Average the piecewise-linear field between transported dual endpoints.

    The offsets lower and upper are relative to the moving vertex in units
    of h. A projected edge can reverse under a rotation even when the full
    3-D deformation is nonsingular. A zero span is a point evaluation.
    """
    if not (abs(shift)<=1.e8):raise ValueError('invalid material coordinates')
    if not (math.isfinite(lower) and math.isfinite(upper)):
        raise ValueError('invalid material dual endpoints')
    k=math.floor(shift+.5)
    t=shift-k
    # Coarse sites have fixed coordinates even when their array indices change.
    # Search between the site and a possible midpoint to avoid a tie at the site.
    target=(index+k-.5*(size-1))*h
    center=np.searchsorted(axis,target-.25*h)
    right=len(axis)-1-left
    if left<0 or not left<center<right:
        raise ValueError('material outside refined metric guard')
    if abs(axis[center]-target)>1.e-9*h:
        raise ValueError('missing coarse gravity node')
    lo=t+min(lower,upper)
    hi=t+max(lower,upper)
    # Each linear segment contributes its two endpoint weights. Positions
    # relative to the bin are exact multiples of half the reference spacing.
    first=center
    a=0.
    while lo<a:
        if first==left:raise ValueError('material outside refined metric patch')
        first-=1
        a=.5*round(2.*(axis[first]-axis[center])/h)
    # When both endpoints lie right of the center, omit empty intervals.
    while first<right and a<lo:
        b=.5*round(2.*(axis[first+1]-axis[center])/h)
        if b>lo:break
        first+=1
        a=b
    if lo==hi and a==lo:
        w[0]=1.
        return first,1
    j=first
    w[0]=0.
    while a<hi:
        if j==right:raise ValueError('material outside refined metric patch')
        b=.5*round(2.*(axis[j+1]-axis[center])/h)
        if not (b-a==.5 or b-a==1.):
            raise ValueError('invalid refined gravity interval')
        i=j-first
        w[i+1]=0.
        l,r=max(a,lo),min(b,hi)
        weight=1. if lo==hi else (r-l)/(hi-lo)
        u=(.5*(r+l)-a)/(b-a)
        w[i]+=weight*(1.-u)
        w[i+1]=weight*u
        j+=1
        a=b
    return first,j-first+1


@njit(cache=True)
def _rim_sample(dx,shape,m,n,x,y,coef,U,g,ax,ay,limits):
    """Use the same moving, face-cut dual cells as the GPU action."""
    mx,my,nz=shape
    if U.shape[0]<10 or U.shape[1]!=len(ax) or U.shape[2]!=len(ay) or U.shape[3]!=nz:
        raise ValueError('inconsistent refined gravity shape')
    # An elongated cell can touch more than five refined gravity nodes.
    weights=np.empty((3,max(4,len(ax)-2*limits[0],len(ay)-2*limits[1])))
    sx=my*nz
    lx=.5*(-coef[9,x,y]+m[0,n-sx]-m[0,n])/dx[0] if x>0 else 0.
    rx=.5*(coef[11,x,y]+m[0,n+sx]-m[0,n])/dx[0] if x<mx-1 else 0.
    ly=.5*(-coef[10,x,y]+m[1,n-nz]-m[1,n])/dx[1] if y>0 else 0.
    ry=.5*(coef[12,x,y]+m[1,n+nz]-m[1,n])/dx[1] if y<my-1 else 0.
    ix,nx=_rim_axis(ax,limits[0],dx[0],x,mx,(m[0,n]+coef[7,x,y])/dx[0],lx,rx,weights[0])
    iy,ny=_rim_axis(ay,limits[1],dx[1],y,my,(m[1,n]+coef[8,x,y])/dx[1],ly,ry,weights[1])
    _gather(U,g,weights,ix,nx,iy,ny,n%nz,nz,m[2,n]/dx[2])


@njit(cache=True,inline='always')
def _inverse(a,b):
    for i in range(3):
        for j in range(3):
            b[i,j]=(a[(j+1)%3,(i+1)%3]*a[(j+2)%3,(i+2)%3]
                   -a[(j+1)%3,(i+2)%3]*a[(j+2)%3,(i+1)%3])
    d=a[0,0]*b[0,0]+a[0,1]*b[1,0]+a[0,2]*b[2,0]
    if not d>0.:raise ValueError('nonpositive metric or material determinant')
    for i in range(3):
        for j in range(3):b[i,j]/=d
    return d


@njit(cache=True,nogil=True)
def _assemble(m,U,coef,metrics,start,shape,offset,guard,dx,sign,monitor_x,monitor_y,cache,
              ax=None,ay=None,limits=None,normal=None):
    """Cache velocity-independent terms of the discrete action in strips.

    For u=V+beta, s=alpha²-u^T gamma u, each nodal Lagrangian divided by
    sign and quadrature weight is
        L = -a sqrt(s) - b s/2 - d/2 + u^T K u/2 .
    Here K, b, d are averages over the actual oriented edge triples.
    """
    mx,my,nz=shape
    gamma=np.empty((3,3))
    inv=np.empty((3,3))
    Q=np.empty((3,3))
    C=np.empty((3,3))
    h=np.empty(3)
    factors=np.empty(3)
    u=np.empty(3)
    peak=0.
    min_det=np.inf
    face_x=face_y=interior=np.inf
    min_s=np.inf
    for l in range(len(metrics)):
        n=start+l
        x=n//(my*nz)
        y=n//nz%my
        z=n%nz
        g=metrics[l]
        if normal is None:
            if limits is None:
                _sample(dx,offset,guard,shape,m,n,x,y,coef,U,g)
            else:
                _rim_sample(dx,shape,m,n,x,y,coef,U,g,ax,ay,limits)
        for i in range(3):
            for j in range(3):gamma[i,j]=g[1+i,1+j]
        det=_inverse(gamma,inv)
        if not (gamma[0,0]>0. and gamma[0,0]*gamma[1,1]>gamma[0,1]**2):
            raise ValueError('spatial metric not positive')
        a2=-g[0,0] if normal is None else normal[0,l]**2
        c=cache[n]
        k=0
        for i in range(3):
            if normal is None:
                beta=0.
                for j in range(3):beta+=inv[i,j]*g[0,1+j]
                a2+=g[0,i+1]*beta
            else:
                beta=normal[1+i,l]
            c[12+i]=beta
            u[i]=m[i+3,n]+beta
            for j in range(i,3):
                c[k]=gamma[i,j]
                c[k+6]=0.
                k+=1
        s=a2
        for i in range(3):
            for j in range(3):s-=u[i]*gamma[i,j]*u[j]
        if not (s>0. and a2>0.):raise ValueError('non-timelike material flow')
        min_s=min(min_s,s)
        root=math.sqrt(a2*det)
        w=coef[5,x,y]
        c[15]=a2
        c[16]=6*w
        c[17]=0.
        c[18]=0.
        c[19]=coef[6,x,y]
        b=coef[0,x,y]
        p=coef[1,x,y]
        for i in range(3):
            scale=1. if i==0 else b if i==1 else p
            factors[i]=(3*w+sign*coef[2+i,x,y])*scale**2
        count=(2 if 0<x<mx-1 else 1)*(2 if 0<y<my-1 else 1)*2
        for quad in range(8):
            px,py,pz=quad&1,(quad>>1)&1,(quad>>2)&1
            if (x==0 and not px) or (x==mx-1 and px) or (y==0 and not py) or (y==my-1 and py):
                continue
            h[0]=coef[11 if px else 9,x,y]
            h[1]=coef[12 if py else 10,x,y]
            h[2]=dx[2]
            nb=(n+(2*px-1)*my*nz,n+(2*py-1)*nz,n-z+(z+2*pz-1)%nz)
            for j in range(3):
                one=(2*((quad>>j)&1)-1)/h[j]
                for i in range(3):Q[i,j]=(i==j)+one*(m[i,nb[j]]-m[i,n])
            jac=_inverse(Q,C)
            min_det=min(min_det,jac)
            if x==0 or x==mx-1:face_x=min(face_x,jac)
            if y==0 or y==my-1:face_y=min(face_y,jac)
            if 0<x<mx-1 and 0<y<my-1:interior=min(interior,jac)
            volume=jac*root/(b*p)
            weight=h[0]*h[1]*coef[13,x,y]/count
            c[17]+=3*w*weight/volume
            adv2=0.
            speed2=0.
            for i in range(3):
                adv=0.
                light2=0.
                for j in range(3):
                    adv+=C[i,j]*u[j]
                    for k in range(3):light2+=a2*C[i,j]*inv[j,k]*C[i,k]
                if not light2>0.:raise ValueError('degenerate light cone')
                v=abs(adv)+math.sqrt(light2)
                if i==0:monitor_x[x+px-1]=max(monitor_x[x+px-1],v)
                if i==1:monitor_y[y+py-1]=max(monitor_y[y+py-1],v)
                adv2+=(adv/h[i])**2
                speed2+=light2/h[i]**2
            peak=max(peak,math.sqrt(adv2)+math.sqrt(speed2))
            k=6
            for i in range(3):
                for j in range(i,3):
                    v=0.
                    for a in range(3):v+=C[a,i]*factors[a]*C[a,j]
                    v*=volume*weight
                    c[k]+=v/a2
                    c[18]+=inv[i,j]*v*(1 if i==j else 2)
                    k+=1
    return peak,min_det,min_s,face_x,face_y,interior


_IJ=np.triu_indices(4)


def _adm_source(q,U):
    """Encode once per ALE operation, in strips to bound host scratch."""
    data=np.empty_like(U[:10])
    ix,iy=q.info['rim']['limits']
    sy=slice(iy,len(q.y)-iy)
    for i in range(ix,len(q.x)-ix,6):
        sx=slice(i,min(i+6,len(q.x)-ix))
        ref=geometry.metric(q.x[sx,None],q.y[None,sy],q.D)[0][_IJ]
        data[:,sx,sy]=adm.encode(U[:10,sx,sy],ref[...,None])
    adm_filter.apply_cpu(q,data)
    return data


@njit(cache=True,nogil=True)
def _adm_gather(dx,shape,values,coef,start,out,data,ax,ay,limits):
    for j in range(len(out)):
        n=start+j
        _rim_sample(dx,shape,values,n,n//(shape[1]*shape[2]),n//shape[2]%shape[1],
                    coef,data,out[j],ax,ay,limits)


def _proper(v,alpha,beta,L):
    """Spatial four-velocity in the local slice-normal orthonormal frame."""
    a,b,c,d,e,f=L
    x,y,z=v+beta
    r=np.stack((a*x+b*y+c*z,d*y+e*z,f*z))
    s=alpha**2-np.einsum('i...,i...->...',r,r)
    if not np.all(s>0.):raise ValueError('non-timelike material flow')
    return r/np.sqrt(s)


def _velocity(w,alpha,beta,L):
    gamma=np.hypot(np.hypot(1.,w[0]),np.hypot(w[1],w[2]))
    return adm.solve_transpose(L,alpha*(w/gamma))-beta


def _phase(q,U,m,axes,coef,phase,monitors,face_det=None,encoded=None,*,
           save_proper=None,restore_proper=False):
    shape=q.body
    cache=np.empty((q.mn,20))
    metrics=np.array([0.,np.inf,np.inf])
    guard=tuple(q.info.get('guard',(q.ox,q.oy)))
    rim=q.info.get('rim')
    grid=(q.x,q.y,tuple(rim['limits'])) if rim else ()
    values=m[:,phase].reshape(6,-1)
    use_adm=bool(q.info.get('adm_transfer'))
    if use_adm and encoded is None:encoded=_adm_source(q,U)
    for j in range(0,q.mx,3):
        x=axes[0][j:j+3,None,None]+m[0,phase,j:j+3]
        y=axes[1][None,:,None]+m[1,phase,j:j+3]
        g=geometry.metric(x,y,q.D)[0]
        base=np.ascontiguousarray(g.reshape(4,4,-1).transpose(2,0,1))
        normal=None
        if use_adm:
            increments=np.zeros_like(base)
            _adm_gather((q.dx,q.dy,q.dz),shape,values,coef,j*q.my*q.c.nz,
                        increments,encoded,*grid)
            i0,i1=_IJ
            alpha,beta,L=adm.normal_frame(increments[:,i0,i1].T,base[:,i0,i1].T)
            normal=np.vstack((alpha,beta))
            a,b,c,d,e,f=L
            base[:,1,1]=a*a
            base[:,1,2]=base[:,2,1]=a*b
            base[:,1,3]=base[:,3,1]=a*c
            base[:,2,2]=b*b+d*d
            base[:,2,3]=base[:,3,2]=b*c+d*e
            base[:,3,3]=c*c+e*e+f*f
            start=j*q.my*q.c.nz
            strip=slice(start,start+len(base))
            if save_proper is not None:
                save_proper[:,strip]=_proper(values[3:,strip],alpha,beta,L)
            if restore_proper:
                values[3:,strip]=_velocity(values[3:,strip],alpha,beta,L)
        test=_assemble(values,U,coef,base,j*q.my*q.c.nz,shape,(q.ox,q.oy,0),guard,
                       (q.dx,q.dy,q.dz),1-2*phase,*monitors,cache,*grid,normal=normal)
        metrics[0]=max(metrics[0],test[0])
        metrics[1:]=np.minimum(metrics[1:],test[1:3])
        if face_det is not None:np.minimum(face_det,test[3:],out=face_det)
    if not np.all(np.isfinite(metrics)):raise ValueError('invalid ALE geometry')
    return cache,metrics


@njit(cache=True,nogil=True)
def _charges(v,cache,params):
    """Nodal canonical P_i and Legendre energy with exact 4x4 derivative.

    params define three uniform velocity offsets and one dilation per phase.
    Jacobian uses dE/dV = V^T dP/dV at fixed metric and configuration.
    """
    total=np.zeros(4)
    compensation=np.zeros(4)
    jac=np.zeros((4,4))
    gamma=np.empty((3,3))
    K=np.empty((3,3))
    vel=np.empty(3)
    u=np.empty(3)
    gv=np.empty(3)
    kv=np.empty(3)
    change=np.empty(3)
    term=np.empty(4)
    speed2=0.
    for n in range(len(cache)):
        c=cache[n]
        k=0
        for i in range(3):
            for j in range(i,3):
                gamma[j,i]=gamma[i,j]=c[k]
                K[j,i]=K[i,j]=c[6+k]
                k+=1
            change[i]=params[i]+params[3]*v[i,n]
            vel[i]=v[i,n]+change[i]
            u[i]=vel[i]+c[12+i]
        s=c[15]
        uku=0.
        d2=0.
        for i in range(3):
            gv[i]=kv[i]=0.
            for j in range(3):
                gv[i]+=gamma[i,j]*u[j]
                kv[i]+=K[i,j]*u[j]
                d2+=change[i]*gamma[i,j]*change[j]
            s-=gv[i]*u[i]
            uku+=kv[i]*u[i]
        if not s>0.:raise ValueError('velocity correction is not timelike')
        speed2=max(speed2,d2/c[15])
        root=math.sqrt(s)
        dust=c[16]/root
        weight=c[19]
        term[3]=weight*(c[16]*root+.5*(c[17]*s+c[18]-uku))
        for i in range(3):
            term[i]=weight*((dust+c[17])*gv[i]+kv[i])
            term[3]+=vel[i]*term[i]
            for j in range(3):
                a=weight*((dust+c[17])*gamma[i,j]+dust*gv[i]*gv[j]/s+K[i,j])
                jac[i,j]+=a
                jac[i,3]+=a*v[j,n]
                jac[3,j]+=a*vel[i]
                jac[3,3]+=a*vel[i]*v[j,n]
        for i in range(4):
            y=term[i]-compensation[i]
            new=total[i]+y
            compensation[i]=(new-total[i])-y
            total[i]=new
    return total,jac,math.sqrt(speed2)


def _balance(m,phase,cache,goal):
    v=m[3:,phase].reshape(3,-1)
    params=np.zeros(4)
    scale=abs(goal[3])
    if not scale>0.:raise ValueError('zero reference energy')
    # A fixed, small number of solves for global moments, not a mesh or
    # time-step search. No element-wise stress modification.
    for i in range(5):
        charges,jac,dv=_charges(v,cache,params)
        err=float(np.max(abs(charges-goal))/scale)
        if i==0:initial=err
        if err<3.e-13:break
        if i==4:raise ValueError('insufficient moment accuracy')
        params+=np.linalg.solve(jac,goal-charges)
    if dv>1.e-2:raise ValueError('velocity projection exceeds 0.01 c')
    for j in range(3):v[j]+=params[j]+params[3]*v[j]
    return dict(before=initial,after=err,velocity_correction_c=dv,coefficients=params.tolist())


def _redistribute(axis,speed,strength,max_motion=.5):
    """Equidistribute label travel time, keeping both free faces fixed."""
    if np.any(speed<=0.) or not np.all(np.isfinite(speed)):raise ValueError('invalid label speeds')
    h=np.diff(axis)
    travel=np.r_[0.,np.cumsum(h/speed)]
    target=np.interp(np.linspace(0.,travel[-1],len(axis)),travel,axis)
    delta=target-axis
    # Geometric limits apply only to mesh motion. Restrict movement to
    # half a neighboring cell and avoid compressing the other side into
    # extremely small elements. Neither strain nor velocity is clipped.
    relative=float(np.max(abs(delta[1:-1])/np.minimum(h[:-1],h[1:])))
    if relative>0.:strength=min(strength,max_motion/relative)
    dh=np.diff(delta)
    h0=(axis[-1]-axis[0])/(len(axis)-1)
    for mask,limit in ((dh<0,.5*h0),(dh>0,2.5*h0)):
        if mask.any():strength=min(strength,float(np.min((limit-h[mask])/dh[mask])))
    return axis+max(0.,strength)*delta


def _interpolate_axis(a,axis,old,new):
    """Local cubic reconstruction at fixed material labels, no z filtering."""
    if np.array_equal(old,new):return a
    dest=np.empty_like(a,order='C')
    s=np.moveaxis(a,axis,0)
    d=np.moveaxis(dest,axis,0)
    for i,x in enumerate(new):
        if x==old[i]:
            d[i]=s[i]
            continue
        base=max(0,min(len(old)-4,int(np.searchsorted(old,x))-2))
        support=range(base,base+4)
        d[i]=0.
        for j in support:
            weight=math.prod((x-old[k])/(old[j]-old[k]) for k in support if k!=j)
            d[i]+=weight*s[j]
    return dest


def _report(metrics,dt):
    return dict(grid_light_courant=float(np.max(metrics[:,0]))*dt,
                min_det_map=float(np.min(metrics[:,1])),min_clock_sq=float(np.min(metrics[:,2])))


def _free_tangents(min_det,face_det):
    # A longer secant along a tightly curved free surface can be much
    # shorter in space than its arc. Leave the compressed face's material
    # samples in place and redistribute only its normal axis. The two
    # entries refer to the tangential axes x and y (hence the reversal).
    # Uniform compression can attain the same minimum in the bulk and
    # on the faces. Do not pin a whole axis in that case.
    return tuple(bool(d==min_det and d<1. and face_det[2]>1.05*d)
                 for d in face_det[1::-1])


def rezone_state(q,state,*,strength=.5,face_motion=.5):
    """Once per accepted mesh epoch, after gravity remap and before Solver().

    On acceptance only q.info['ale_axes'] and the returned material change.
    On an unsuitable candidate leave the accepted physical state untouched.
    Invalid *input* is an error, never silently repaired.
    """
    if not 0.<strength<=1.:raise ValueError('expected ALE strength in (0,1]')
    if not 0.<face_motion<=.5:raise ValueError('invalid face redistribution distance')
    report=dict(accepted=False,strength=strength)
    if state is None:return state,dict(report,reason='initial reference mesh')
    m,U=state['material'],state['metric']
    if m.shape!=(6,2,*q.body) or U.shape!=(20,*q.shape) or m.dtype!=np.float64 or U.dtype!=np.float64:
        raise ValueError('ALE expects the remapped FP64 gravity and material states')
    if not np.any(m):return state,dict(report,reason='static equilibrium')
    axes=labels(q)
    coef=_coefficients(q,axes)
    speed=(np.zeros(q.mx-1),np.zeros(q.my-1))
    metrics=np.empty((2,3))
    face_det=np.full(3,np.inf)
    encoded=_adm_source(q,U) if q.info.get('adm_transfer') else None
    # Coordinate velocities at different labels live inside different
    # local light cones. Interpolate unconstrained normal-frame components,
    # then enforce the same four integrated charges as before.
    work=m if encoded is None else m.copy(order='C')
    goals=[]
    for ph in range(2):
        save=None if encoded is None else work[3:,ph].reshape(3,-1)
        cache,metrics[ph]=_phase(q,U,m,axes,coef,ph,speed,face_det,encoded,save_proper=save)
        goals.append(_charges(m[3:,ph].reshape(3,-1),cache,np.zeros(4))[0])
        del cache
    report['old']=_report(metrics,q.dt)
    report['old']['min_det_by_location']=dict(zip(('x_face','y_face','interior'),face_det.tolist()))
    pinned=_free_tangents(report['old']['min_det_map'],face_det)
    report['fixed_tangents']=[k for k,fixed in zip('xy',pinned) if fixed]
    report['max_cell_fraction']=face_motion if any(pinned) else .5
    candidate=tuple(a if fixed else _redistribute(a,v,strength,report['max_cell_fraction'])
                    for a,v,fixed in zip(axes,speed,pinned))
    shift=max(np.max(abs(a-b)) for a,b in zip(axes,candidate))
    if shift<1.e-10:return state,dict(report,reason='stationary labels')
    new=work
    for i,(a,b) in enumerate(zip(axes,candidate),2):
        new=_interpolate_axis(new,i,a,b)
    if np.shares_memory(new,m):raise RuntimeError('ALE state must be independent')
    projection=[]
    try:
        target=_coefficients(q,candidate)
        for ph in range(2):
            cache,metrics[ph]=_phase(q,U,new,candidate,target,ph,speed,encoded=encoded,
                                     restore_proper=encoded is not None)
            balance=_balance(new,ph,cache,goals[ph])
            del cache
            projection.append(balance)
            if balance['velocity_correction_c']:
                cache,metrics[ph]=_phase(q,U,new,candidate,target,ph,speed,encoded=encoded)
                del cache
    except (ValueError,FloatingPointError,np.linalg.LinAlgError) as exc:
        return state,dict(report,reason=f'unsafe rezone: {exc}')
    report.update(new=_report(metrics,q.dt),projection=projection,max_label_motion=float(shift))
    report['min_det_ratio']=report['new']['min_det_map']/report['old']['min_det_map']
    if not .95<=report['min_det_ratio']<=1.05:
        return state,dict(report,reason='rezone changes minimum determinant by more than 5%')
    ratio=report['new']['grid_light_courant']/report['old']['grid_light_courant']
    if ratio>.985:return state,dict(report,reason='insufficient CFL improvement')
    q.info['ale_axes']=[a.tolist() for a in candidate]
    report.update(accepted=True,reason='redistributed material labels')
    return dict(state,material=new),report
