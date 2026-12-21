"""Independent Einstein constraint audit for a local collision snapshot.

Only R_abij with both i,j spatial is needed. The raw check differences
the full metric. The second check reconstructs R of each cold branch
from its three sectional curvatures and orthonormal coframe. Difference
only the evolving metric remainder. Neither check uses g_tt, reduced
evolution equations, or stress to reconstruct the reference curvature.
"""
import numpy as np

if __package__:
    from . import impact_geometry as geom,impact_material as mat
else:
    import impact_geometry as geom,impact_material as mat


_A,_B=np.triu_indices(4,1)
_I,_J=np.triu_indices(3,1)
_I+=1
_J+=1
_a,_b,_i,_j=_A[:,None],_B[:,None],_I[None,:],_J[None,:]


def _sectional(pair,t,xyz,side):
    # In ds^2+B(s)^2 dtheta^2+rho^2 dphi^2 the three curvatures are
    # -B''/B, -B'' cos(theta)/rho, (1-B'^2) cos(theta)/(B rho).
    labels,E,_=geom.frame(pair,t,xyz,side)
    C=np.sin((pair.a-abs(labels[:,0]))/pair.h)
    B=pair.a-pair.h*C
    q=np.cos(labels[:,1])
    J=pair.h*C/B
    L=pair.h*C*q/(pair.R+B*q)
    out=np.zeros((len(xyz),6,3))
    for s,r,K in ((0,1,-J),(0,2,-L),(1,2,J*L)):
        x,y=E[:,s],E[:,r]
        def wedge(a,b):
            return x[:,a]*y[:,b]-x[:,b]*y[:,a]
        out+=(K/pair.h**2)[:,None,None]*wedge(_A,_B)[:,:,None]*wedge(_I,_J)[:,None,:]
    return out


def _product(inv,d):
    # Nonlinear connection products in R_abij with the first index lowered.
    L=.5*(d.swapaxes(1,2)+np.moveaxis(d,1,3)-d)
    G=np.einsum('nkl,nlij->nkij',inv,L)
    def term(i,j):
        return np.einsum('nkmr,nkmr->nmr',G[:,:,_b,i],L[:,:,_a,j])
    return term(_i,_j)-term(_j,_i)


def _differences(g,gt,k,h,stride,composed=False):
    # Hessian entries involving two time derivatives drop out identically.
    d=np.empty((len(k),4,4,4))
    q=np.empty((len(k),4,4,4,4))
    d[:,0]=gt[k]
    for i,s in enumerate(stride,1):
        d[:,i]=(g[k+s]-g[k-s])/(2*h)
        q[:,i,0]=q[:,0,i]=(gt[k+s]-gt[k-s])/(2*h)
        r=2*s if composed else s
        q[:,i,i]=((g[k+r]-g[k])+(g[k-r]-g[k]))/((4. if composed else 1.)*h*h)
        for j,r in enumerate(stride[:i-1],1):
            q[:,i,j]=q[:,j,i]=((g[k+s+r]-g[k-s+r])-(g[k+s-r]-g[k-s-r]))/(4*h*h)
    linear=.5*(q[:,_b,_i,_a,_j]+q[:,_a,_j,_b,_i]
               -q[:,_b,_j,_a,_i]-q[:,_a,_i,_b,_j])
    return d,linear


def _projection(inv,curvature):
    # G^0_0 = -R^ij_ij summed over i<j. G^0_i = sum_j R^0j_ij.
    out=np.zeros((len(inv),4))
    for n,(i,j) in enumerate(zip(_I,_J)):
        def raised(l,r):
            w=inv[:,l,_A]*inv[:,r,_B]-inv[:,l,_B]*inv[:,r,_A]
            return np.sum(w*curvature[:,:,n],axis=1)
        out[:,0]-=raised(i,j)
        out[:,i]+=raised(0,j)
        out[:,j]-=raised(0,i)
    return out


def _stress(c,direct=False):
    # Re-evaluate the actual source, including both signs and the loaded
    # massless face, with precisely the same state as the reported step.
    m=c.material
    u,_,D,dP=c.state[:4]
    _,face,_=c.evaluate()
    g,xx,xyz=m.metric(c.t,D,u,c.origin,value_only=True,positions=True)
    Q=m.q0+m.gradient(D,np.zeros_like(face))
    Q[...,0,:,:]+=mat._outer(face,m.face_r)
    if c.config.get('mixed'):
        if __package__:from . import impact_oblique
        else:import impact_oblique
        matter=impact_oblique.constitutive(m,g,Q,m.p0+dP,*impact_oblique.tail(c.state)[1:])[1]
    else:
        v=mat.velocity(g,Q,m.p0+dP,m.w,m.c,m.sgn)-m.vround
        matter=mat.evaluate(g,Q,v,m.w,m.c,m.sgn)
    T,delta=c.source(xyz,xx,matter.dg,c.metric()[0],*c.references(c.t))
    if c.config.get('conservative') and not direct:
        return c.conserved_source(T,delta,c.state[4])
    return T,delta


def momentum_balance(c,*,direct=True):
    """Return variational charge density change and its conservation-law rate.

    M^mu_nu = sqrt(-g) g^mu a T_a nu. The continuum identity is
    d_t M^0_nu = .5 sqrt(-g) T^ab d_nu g_ab - d_i M^i_nu.
    Analytic incident solutions are removed before spatial differencing.
    Returned arrays have axes (nx-2,ny-2,nz-2,4), in lab coordinates.
    """
    def density(g,d,T):
        inv=np.linalg.inv(g)
        M=np.sqrt(-np.linalg.det(g))[...,None,None]*(inv@T)
        force=.5*np.einsum('...ij,...kij->...k',M@inv,d)
        return M,force

    h=c.mesh.dx
    u,ut=c.state[:2]
    g,_=c.metric()
    T,_=_stress(c,direct)
    d=np.empty(g.shape[:-2]+(4,4,4))
    d[...,0,:,:]=ut
    for i in range(3):
        d[...,i+1,:,:]=(np.roll(u,-1,i)-np.roll(u,1,i))/(2*h)
    cold_M,cold_F=np.zeros_like(g),np.zeros(g.shape[:-1])
    for side in (-1,1):
        m,a,s=geom.cold(c.pair,c.t,c.xyz,side)
        M,F=density(m,a,s)
        cold_M+=M
        cold_F+=F
        d+=a
    M,F=density(g,d,T)
    M-=cold_M
    F-=cold_F
    for i in range(3):
        flux=M[...,i+1,:]
        F-=(np.roll(flux,-1,i)-np.roll(flux,1,i))/(2*h)
    inner=np.s_[1:-1,1:-1,1:-1]
    return M[inner][...,0,:].copy(),F[inner].copy()


def compatibility_rate(c):
    """Independent mixed-index rate from switching D0 D0 to D+ D-.

    Add this to the unmodified mixed rate from momentum_balance(...,
    direct=False) when testing the six-field method. The unmodified
    continuum-stencil comparison remains useful as a separate check.
    """
    if not c.config.get('compatible'):
        raise ValueError('expected the integrated stress field')
    h=c.mesh.dx
    g,_=c.metric()
    x=np.zeros(g.shape[:3])
    for i in range(3):
        y=np.moveaxis(c.state[5][...,i],i,0)
        lap=y[3:-1]-2*y[2:-2]+y[1:-3]
        wide=.25*(y[4:]-2*y[2:-2]+y[:-4])
        np.moveaxis(x,i,0)[2:-2]+=(lap-wide)/(h*h)
    return (x[...,None]*g[...,0,:])[1:-1,1:-1,1:-1]


def acceleration_sensitivity(c):
    """Single-state GH response to replacing just the charge components.

    No new physical step or update. Leave the same geometric and bond
    terms in place. Reconstruct the direct densitized temporal row from
    the variational source. The comparison includes both phase signs.
    """
    if __package__:from . import impact_gravity
    else:import impact_gravity
    if not c.config.get('conservative'):raise ValueError('need evolved charges')
    T,_=_stress(c)
    _,dT=_stress(c,direct=True)
    g,gt=c.metric()
    inv=np.linalg.inv(g)
    root=np.sqrt(-np.linalg.det(g))[...,None,None]
    error=(root*(inv@dT@inv))[...,0,:]-c.state[4]
    correction=np.zeros_like(g)
    correction[...,0,:]=correction[...,:,0]=error
    trial=T+g@correction@g/root
    acc=c.evaluate()[0][1]
    if __package__:from . import impact_blocks
    else:import impact_blocks
    revised=impact_blocks.rhs(c,g,gt,trial,*c.references(c.t))[0]
    norm=np.linalg.norm(acc)
    return dict(absolute_max=float(abs(revised-acc).max()),
                relative_l2=float(np.linalg.norm(revised-acc)/norm) if norm else None,
                baseline_max=float(abs(acc).max()))


def _stats(raw,analytic,source,change,mask):
    count=int(mask.sum())
    if not count:
        return {'count':0}
    def rms(x):
        return float(np.sqrt(np.mean(np.sum(x*x,axis=1))))
    src=rms(source[mask])
    delta=rms(change[mask])
    def phase(x):
        y=x[mask]
        size=rms(y)
        return dict(peak=float(abs(y).max()),rms=size,
                    component_peak=abs(y).max(axis=0).tolist(),
                    component_rms=np.sqrt(np.mean(y*y,axis=0)).tolist(),
                    over_source=size/src if src else None,
                    over_change=size/delta if delta else None)
    return dict(count=count,source_rms=src,change_rms=delta,
                raw=phase(raw),analytic=phase(analytic))


def report(collision,*,direct=False,composed=False):
    """JSON-ready diagnostics. Regions overlap. RMS uses the uniform lab grid.

    The interface band contains all stencils sampling a cold support jump.
    The contact region encloses both cold excess radii and the earliest
    interaction light cone, plus two grid cells. It is a geometric selection
    independent of the measured residual and the magnitude of stress changes.
    composed=True explicitly probes the alternative D0(D0(u)) diagonal
    Hessian on a two-cell interior. This derivative misses checkerboards.
    Keep the usual three-point diagnostic to reveal those modes.
    """
    c=collision
    h,p,t=c.mesh.dx,c.pair,c.t
    T,delta=_stress(c,direct)
    def flat(x):
        return x.reshape(-1,4,4)
    T,delta=flat(T),flat(delta)
    g,gt=map(flat,c.metric())
    u,ut=map(flat,c.state[:2])
    xyz=c.xyz.reshape(-1,3)
    nx,ny,nz=c.xyz.shape[:3]
    stride=(ny*nz,nz,1)
    r=2 if composed else 1
    if min(nx,ny,nz)<=2*r:
        raise ValueError('grid too small for this constraint stencil')
    interior=np.arange(len(xyz)).reshape(nx,ny,nz)[r:-r,r:-r,r:-r].ravel()
    raw,analytic,source,change=np.empty((4,len(interior),4))
    for start in range(0,len(interior),4096):
        part=slice(start,start+4096)
        k=interior[part]
        inv=np.linalg.inv(g[k])
        source[part]=np.einsum('ni,nij->nj',inv[:,0],T[k])
        change[part]=np.einsum('ni,nij->nj',inv[:,0],delta[k])
        d,R=_differences(g,gt,k,h,stride)
        raw[part]=_projection(inv,R+_product(inv,d))-source[part]
        d,R=_differences(u,ut,k,h,stride,composed)
        for side in (-1,1):
            cold,grad,_=geom.cold(p,t,xyz[k],side)
            R+=_sectional(p,t,xyz[k],side)-_product(np.linalg.inv(cold),grad)
            d+=grad
        analytic[part]=_projection(inv,R+_product(inv,d))-source[part]
    if not all(np.isfinite(x).all() for x in (raw,analytic,source,change)):
        raise FloatingPointError('nonfinite constraint diagnostic')

    X,Y,Z=xyz[interior].T
    interface=np.zeros(len(interior),bool)
    dt=max(t,0.)
    radius=np.sqrt(4*p.a*p.gamma*p.v*dt)+dt+2*h
    contact=abs(Z)<=(1+p.v)*dt+2*h
    for side,ref in zip((-1,1),c.references(t)):
        inside=np.any(flat(ref[2])!=0.,axis=(1,2))
        for i,s in enumerate(stride):
            for offset in (s,*(s+j for r in stride[:i] for j in (-r,r))):
                for sign in (-1,1):
                    interface|=inside[interior]!=inside[interior+sign*offset]
        contact&=abs(np.hypot(X-side*p.b/2,Y)-p.R)<=radius
    regions=dict(all=np.ones_like(interface),interface=interface,smooth=~interface,contact=contact)
    out={name:_stats(raw,analytic,source,change,mask) for name,mask in regions.items()}
    norm=float(np.sum(raw*raw))
    out.update(t=float(t),step=int(c.step),dx=h,analytic_diagonal='D0D0' if composed else 'D+D-',
               source_kind='conserved' if c.config.get('conservative') and not direct else 'direct',
               interface_squared_fraction=float(np.sum(raw[interface]**2))/norm if norm else None,
               stress_change_max=float(abs(delta[interior]).max()),
               raw_peak_xyz=xyz[interior[np.argmax(abs(raw))//4]].tolist(),
               analytic_peak_xyz=xyz[interior[np.argmax(abs(analytic))//4]].tolist())
    return out
