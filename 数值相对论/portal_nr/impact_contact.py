"""Unilateral contact of two deforming graph meshes. Lab coordinates, c=1.

The two traces carry no concentrated mass. Each terminal prism contributes
its own nonlinear compliance at fixed canonical momentum. In a linearization,
nonpenetration constraints live on the overlay of the two projected surfaces.
At each such point the force is normal to the opposing triangle (or both
edges). Tangential relative motion is not constrained. Phases never mix.
"""
import numpy as np
from numba import njit
if __package__:
    from . import impact_material as mat
else:
    import impact_material as mat

def topology(a,b):
    """Two congruent rectangles, with transverse coordinates swapped."""
    idx=np.arange(a*b).reshape(a,b)
    n=a*b
    l=idx[:-1,:-1].ravel()
    tri=np.concatenate([l[:,None]+[0,b,b+1],l[:,None]+[0,1,b+1]])
    edge=np.concatenate([idx[:-1].ravel()[:,None]+[0,b],
                         idx[:,:-1].ravel()[:,None]+[0,1],
                         l[:,None]+[0,b+1]])
    return np.ascontiguousarray(tri),np.ascontiguousarray(edge)

@njit(inline='always')
def _bin(value,origin,scale,size):
    # Only the lookup index is bounded. Off-grid queries still go through
    # the original physical bounding box and intersection tests.
    if value<=origin:return 0
    t=(value-origin)*scale
    return size-1 if t>=size else int(t)


@njit
def _index(x,items,offset,pad):
    """CSR lists of primitive IDs in overlapping XY cells, in input order."""
    count=len(items)
    if count<96:
        return (0.,0.,0.,0.,1,1),np.array([0,count]),np.arange(count)
    boxes=np.empty((count,4))
    x0=y0=np.inf
    x1=y1=-np.inf
    for k in range(count):
        i=items[k,0]+offset
        a=b=x[i,0]
        c=d=x[i,1]
        for j in range(1,items.shape[1]):
            i=items[k,j]+offset
            a,b=min(a,x[i,0]),max(b,x[i,0])
            c,d=min(c,x[i,1]),max(d,x[i,1])
        # The triangle test admits a narrow band outside its box. Give
        # the broad phase exactly the same endpoints, including roundoff.
        boxes[k,0],boxes[k,1]=a-pad,b+pad
        boxes[k,2],boxes[k,3]=c-pad,d+pad
        x0,x1=min(x0,a-pad),max(x1,b+pad)
        y0,y1=min(y0,c-pad),max(y1,d+pad)
    width,height=x1-x0,y1-y0
    cells=len(x)//2
    nx=cells if height==0. else max(1,int(min(cells,np.sqrt(cells*width/height))))
    ny=max(1,cells//nx)
    spans=np.empty((count,4),np.int32)
    # Avoid allocating a quadratic number of links if one surface is
    # strongly distorted. Coarsening only affects the search structure.
    while True:
        sx=nx/width if width>0. else 0.
        sy=ny/height if height>0. else 0.
        total=0
        for k in range(count):
            a,b=_bin(boxes[k,0],x0,sx,nx),_bin(boxes[k,1],x0,sx,nx)
            c,d=_bin(boxes[k,2],y0,sy,ny),_bin(boxes[k,3],y0,sy,ny)
            spans[k,0],spans[k,1],spans[k,2],spans[k,3]=a,b,c,d
            total+=(1+b-a)*(1+d-c)
        if total<=8*count:break
        nx,ny=(nx+1)//2,(ny+1)//2
    begin=np.zeros(nx*ny+1,np.int64)
    for k in range(count):
        a,b,c,d=spans[k]
        for row in range(c,d+1):
            for col in range(a,b+1):
                begin[row*nx+col+1]+=1
    for i in range(1,len(begin)):
        begin[i]+=begin[i-1]
    order=np.empty(total,np.int64)
    cursor=begin.copy()
    for k in range(count):
        a,b,c,d=spans[k]
        for row in range(c,d+1):
            for col in range(a,b+1):
                cell=row*nx+col
                order[cursor[cell]]=k
                cursor[cell]+=1
    return (x0,y0,sx,sy,nx,ny),begin,order


@njit
def _edge_candidates(x,edges,grid,begin,order,seen,neighbors,k,xmin,xmax,ymin,ymax):
    """Union of overlapping edge boxes. Preserve the exhaustive pair order."""
    x0,y0,sx,sy,nx,ny=grid
    lo,hi=_bin(xmin,x0,sx,nx),_bin(xmax,x0,sx,nx)
    down,up=_bin(ymin,y0,sy,ny),_bin(ymax,y0,sy,ny)
    n=len(x)//2
    count=0
    for row in range(down,up+1):
        for col in range(lo,hi+1):
            cell=row*nx+col
            for j in range(begin[cell],begin[cell+1]):
                l=order[j]
                if seen[l]==k:continue
                seen[l]=k
                a,b=edges[l,0]+n,edges[l,1]+n
                ax,ay=x[a,0],x[a,1]
                bx,by=x[b,0],x[b,1]
                if xmin>max(ax,bx) or xmax<min(ax,bx):continue
                if ymin>max(ay,by) or ymax<min(ay,by):continue
                neighbors[count]=l
                count+=1
    if lo!=hi or down!=up:
        if count>32:
            neighbors[:count].sort()
        else:
            for i in range(1,count):
                item=neighbors[i]
                j=i
                while j>0 and neighbors[j-1]>item:
                    neighbors[j]=neighbors[j-1]
                    j-=1
                neighbors[j]=item
    return count


@njit
def _grow(ids,arms,normal,gap):
    n=len(gap)
    idx=np.empty((2*n,4),np.int64)
    weights=np.empty((2*n,4))
    normals=np.empty((2*n,3))
    gaps=np.empty(2*n)
    idx[:n],weights[:n],normals[:n],gaps[:n]=ids,arms,normal,gap
    return idx,weights,normals,gaps


@njit(cache=not __package__)
def _overlay(x,tri,edges,limit):
    # Gap is affine on every intersection polygon. Its minimum is at
    # a vertex of one triangle or at the crossing of two projected edges.
    n=len(x)//2
    ids=np.empty((limit,4),np.int64)
    arms=np.empty((limit,4))
    normal=np.empty((limit,3))
    gap=np.empty(limit)
    count=0
    for s in range(2):
        grid,begin,order=_index(x,tri,n*(1-s),1.e-14)
        x0,y0,sx,sy,nx,ny=grid
        for i in range(n*s,n*(s+1)):
            X,Y,Z=x[i]
            cell=_bin(X,x0,sx,nx)+nx*_bin(Y,y0,sy,ny)
            for pos in range(begin[cell],begin[cell+1]):
                k=order[pos]
                a,b,c=tri[k,0]+n*(1-s),tri[k,1]+n*(1-s),tri[k,2]+n*(1-s)
                ax,ay,az=x[a]
                bx,by,bz=x[b]
                cx,cy,cz=x[c]
                if X<min(ax,bx,cx)-1.e-14 or X>max(ax,bx,cx)+1.e-14:continue
                if Y<min(ay,by,cy)-1.e-14 or Y>max(ay,by,cy)+1.e-14:continue
                dx,dy=X-ax,Y-ay
                ux,uy,uz=bx-ax,by-ay,bz-az
                vx,vy,vz=cx-ax,cy-ay,cz-az
                d=ux*vy-uy*vx
                if d==0.:raise ValueError('degenerate projected triangle')
                p=(dx*vy-dy*vx)/d
                q=(ux*dy-uy*dx)/d
                if min(p,q,1.-p-q)<-1.e-11:continue
                if count==len(gap):ids,arms,normal,gap=_grow(ids,arms,normal,gap)
                a0=1.-2.*s
                ids[count,0],ids[count,1],ids[count,2],ids[count,3]=i,a,b,c
                arms[count,0],arms[count,1]=-a0,a0*(1.-p-q)
                arms[count,2],arms[count,3]=a0*p,a0*q
                normal[count,0],normal[count,1],normal[count,2]=(uy*vz-uz*vy)/d,(uz*vx-ux*vz)/d,1.
                gap[count]=a0*(az-Z+p*uz+q*vz)
                count+=1
    grid,begin,order=_index(x,edges,n,0.)
    seen=np.full(len(edges),-1,np.int64)
    neighbors=np.empty(len(edges),np.int64)
    for k in range(len(edges)):
        i,j=edges[k,0],edges[k,1]
        X,Y,Z=x[i]
        U,V,W=x[j]
        ux,uy,uz=U-X,V-Y,W-Z
        xmin,xmax=min(X,U),max(X,U)
        ymin,ymax=min(Y,V),max(Y,V)
        matches=_edge_candidates(x,edges,grid,begin,order,seen,neighbors,k,xmin,xmax,ymin,ymax)
        for pos in range(matches):
            l=neighbors[pos]
            a,b=edges[l,0]+n,edges[l,1]+n
            ax,ay,az=x[a]
            bx,by,bz=x[b]
            vx,vy,vz=bx-ax,by-ay,bz-az
            d=ux*vy-uy*vx
            if d==0.:continue
            dx,dy=ax-X,ay-Y
            p=(dx*vy-dy*vx)/d
            q=(dx*uy-dy*ux)/d
            if min(p,q,1.-p,1.-q)<=1.e-11:continue
            if count==len(gap):ids,arms,normal,gap=_grow(ids,arms,normal,gap)
            ids[count,0],ids[count,1],ids[count,2],ids[count,3]=i,j,a,b
            arms[count,0],arms[count,1],arms[count,2],arms[count,3]=p-1.,-p,1.-q,q
            normal[count,0],normal[count,1],normal[count,2]=(uy*vz-uz*vy)/d,(uz*vx-ux*vz)/d,1.
            gap[count]=az-Z+q*vz-p*uz
            count+=1
    return ids[:count],arms[:count],normal[:count],gap[:count]

def overlay(x,top):
    return _overlay(np.ascontiguousarray(x),*top,max(1,3*len(x)))

def tangent(g,Q,v,w,coeff,sign,r):
    """Sign-normalized dL/dx_face, -d²L/dx²|p for Q += dx_face @ r^T.

    The fixed-p derivative includes the velocity Schur complement.
    """
    mv,dot,outer=mat._mv,mat._dot,mat._outer
    gamma,gi,beta,a2,F,j,K=mat._material(g,Q,w,coeff,sign)
    n=mv(F.swapaxes(-1,-2),r)
    z=v+beta
    u=mv(gamma,z)
    s=a2-dot(z,u)
    h=z/a2[...,None]
    H=gi-outer(z,h)
    Hn=mv(H,n)
    tr=np.einsum('...ij,...ij->...',K,H)
    Lx=j[...,None]*mv(K,Hn)-(.5*j*tr-1.5*w*s/j)[...,None]*n
    Kh=mv(K,h)
    J=j[...,None,None]
    bulk=(3.*w/j)[...,None,None]
    A=J*(outer(n,Kh)-dot(h,n)[...,None,None]*K-outer(Kh,n))-bulk*outer(n,u)
    B=J*dot(n,Hn)[...,None,None]*K+bulk*s[...,None,None]*outer(n,n)
    D=bulk*gamma+(j/a2)[...,None,None]*K
    M=D+(6.*w/np.sqrt(s))[...,None,None]*(gamma+outer(u,u/s[...,None]))
    return Lx,B+A@mat._inverse(M,True)[0]@A.swapaxes(-1,-2)

@njit
def _dual(M,b,scales):
    """Dual active set for rigid unilateral constraints. Maintain triangular
    factors as independent rows join and leave. No regularization or spring.
    """
    n=len(b)
    f=np.zeros(n)
    g=b.copy()
    idx=np.empty(n,np.int64)
    active=np.zeros(n,np.bool_)
    R=np.zeros_like(M)
    a=np.empty(n)
    h=np.empty(n)
    k=0
    j=-1
    for _ in range(10*n+5):
        if j<0:
            low=-1.e-14
            for i in range(n):
                if not active[i] and g[i]*scales[i]<low:
                    low=g[i]*scales[i]
                    j=i
            if j<0:return f
        # Solve R^T a = M_Ij, R h = a. New direction (1, -h).
        den=M[j,j]
        for i in range(k):
            v=M[idx[i],j]
            for l in range(i):v-=R[l,i]*a[l]
            a[i]=v/R[i,i]
            den-=a[i]*a[i]
        alpha=-g[j]/den if den>8.e-15 else np.inf
        drop=-1
        for i in range(k-1,-1,-1):
            v=a[i]
            for l in range(i+1,k):v-=R[i,l]*h[l]
            h[i]=v/R[i,i]
            if h[i]>0. and f[idx[i]]<alpha*h[i]:
                alpha=f[idx[i]]/h[i]
                drop=i
        if not np.isfinite(alpha):raise ArithmeticError('contact inequality is inconsistent')
        f[j]+=alpha
        for i in range(k):f[idx[i]]-=alpha*h[i]
        # Increment only the sparse contact neighborhood.
        for i in range(n):
            if not active[i]:
                v=M[i,j]
                for l in range(k):v-=M[i,idx[l]]*h[l]
                g[i]+=alpha*v
        if drop<0:
            active[j]=True
            idx[k]=j
            for i in range(k):R[i,k]=a[i]
            R[k,k]=np.sqrt(den)
            g[j]=0.
            k+=1
            j=-1
        else:
            f[idx[drop]]=0.
            active[idx[drop]]=False
            # Delete a column of R and chase the bulge with rotations.
            for i in range(drop,k-1):
                idx[i]=idx[i+1]
                for l in range(i+2):R[l,i]=R[l,i+1]
            k-=1
            for i in range(drop,k):
                z=np.hypot(R[i,i],R[i+1,i])
                c,s=R[i,i]/z,R[i+1,i]/z
                for l in range(i,k):
                    u,v=R[i,l],R[i+1,l]
                    R[i,l]=c*u+s*v
                    R[i+1,l]=c*v-s*u
    raise ArithmeticError('contact active set did not converge')

def project(x,d,S,graph):
    """Linearized nonpenetration in the local compliance metric."""
    ids,arms,n,gap=graph
    lam=np.zeros(len(gap))
    def gaps(dx):
        return gap+np.einsum('ij,ijk,ik->i',arms,dx[ids],n)
    free=gaps(d)
    mask=free<0.
    if not mask.any():return lam,0.
    L=np.linalg.cholesky(S)
    while True:
        idx,weights,nrm=ids[mask],arms[mask],n[mask]
        chosen,ind=np.unique(idx,return_inverse=True)
        R=np.zeros((len(idx),len(chosen),3))
        R[np.arange(len(idx))[:,None],ind.reshape(-1,4)]=(
            weights[...,None]*np.einsum('ij,ikjl->ikl',nrm,L[idx]))
        R=R.reshape(len(idx),-1)
        scale=np.linalg.norm(R,axis=1)
        R/=scale[:,None]
        f=_dual(R@R.T,free[mask]/scale,scale)
        lam[mask]=f/scale
        trial=d.copy()
        trial[chosen]+=mat._mv(L[chosen],(f@R).reshape(-1,3))
        values=gaps(trial)
        add=(~mask)&(values<-2.e-14)
        if not add.any():
            d[:]=trial
            return lam,max(-values.min(),abs(values[lam>0.]).max(initial=0.))
        mask|=add

def solve(x,base,g,Q,p,w,c,sgn,vol,r,force0,top,initial,*,iterations=192):
    """Solve two complete surface traces of ONE phase, A then B.

    x is the pair of ballistic surface positions, base the reference
    orientation signs. Q is the deformation with zero face offset. The
    iteration budget is a ceiling on the local algebraic solve only.
    Return forces and geometry evaluated on the same equilibrated trace.
    """
    if iterations<1:raise ValueError('need a positive contact iteration budget')
    if not np.all(sgn==np.asarray(sgn).flat[0]):
        raise ValueError('cannot join unlike material phases')
    y=initial.copy()
    history=[]
    damped=False
    for it in range(iterations):
        q=Q+mat._outer(y,r)
        iq,det=mat._inverse(q)
        if not np.all(det*base>0.):raise ArithmeticError('inverted surface volume')
        v=mat.invert(g,p,*mat.mass_terms(g,q,w,c,sgn))
        l,K=tangent(g,q,v,w,c,sgn,r)
        inv=mat._inverse(K,True)[0]
        d=mat._mv(inv,l-force0)
        graph=overlay(x+y,top)
        lam,err=project(x+y,d,inv/vol[:,None,None],graph)
        change=abs(d).max()
        # Small dual error only certifies the linearized problem at y+d.
        # Test the actual intersection polygons at y, including positive
        # separation of a supposedly loaded point. Test force equilibrium
        # independently in displacement units using the local compliance.
        gap=graph[3].min(initial=0.)
        loaded=lam>0.
        contact_error=abs(graph[3][loaded]).max(initial=0.)
        if change<3.e-14 and err<1.e-13 and gap>=-1.e-13 and contact_error<1.e-13:
            reaction=tuple(item[loaded] for item in (*graph[:3],lam))
            ids,weights,normals,multipliers=reaction
            forces=np.zeros_like(y)
            np.add.at(forces,ids,weights[...,None]*(multipliers[:,None]*normals)[:,None,:])
            traction=forces/vol[:,None]
            defect=l-force0+traction
            balance=abs(mat._mv(inv,defect)).max()
            # In a heavily compressed layer a small displacement can
            # correspond to a large force. Also check the force itself.
            scale=(w*abs(r).max(axis=1)+abs(l-force0).max(axis=1)+
                   abs(traction).max(axis=1))
            relative=(abs(defect).max(axis=1)/scale).max()
            if balance<1.e-13 and relative<5.e-10:
                return y,dict(update=change,dual_error=err,zforce=multipliers.sum(),
                              reaction=reaction,active=len(ids),gap=gap,iterations=it+1,
                              force_error=balance,relative_force=relative,contact_error=contact_error)
        # Full projected Newton steps normally converge in a few sweeps.
        # A moving intersection changes the contact Jacobian. Accelerate
        # slow cases with a four-vector Anderson history of the projected
        # displacement residual, never of physical time or momentum.
        # det(q + step @ r^T)/det(q) = 1 + (q^-T r).step exactly.
        normal=mat._mv(iq.swapaxes(-1,-2),r)
        # At a retreating rim the end of the projected overlap can move
        # across a vertex repeatedly. Once two full Anderson histories
        # have failed to settle a steep loaded normal, drop extrapolation
        # and under-relax only this local Newton map. Keep checking the
        # full step, the true geometry and the undamped force above.
        if it>=12 and (damped or abs(graph[2][loaded,:2]).max(initial=0.)>1.):
            damped=True
            d*=.6
        elif it>=4:
            history.append((y.ravel().copy(),d.ravel().copy()))
            if len(history)>5:history.pop(0)
            if len(history)>=3:
                delta_y,delta_d=np.diff(np.asarray(history),axis=0).transpose(1,0,2)
                coeff=np.linalg.lstsq(delta_d.T,d.ravel(),rcond=1.e-9)[0]
                proposal=(.5*d.ravel()-coeff@(delta_y+.5*delta_d)).reshape(d.shape)
                # Do not extrapolate through the orientation barrier.
                if abs(proposal).max()<=3.*change and mat._dot(normal,proposal).min()>-.5:
                    d=proposal
                else:
                    history=history[-1:]
        # Each face change has rank one, so its volume varies affinely.
        # If a Newton direction would cross zero volume, take half the
        # exact distance to that boundary. The unscaled residual above
        # remains the sole convergence test.
        slope=mat._dot(normal,d).min()
        if slope<=-1.:
            d*=-.5/slope
            history.clear()
        y+=d
    raise ArithmeticError(f'contact equilibrium not reached in {iterations} iterations, '
                          f'update={change:.4g}, gap={gap:.4g}, '
                          f'loaded gap={contact_error:.4g}, dual={err:.4g}')

def surface_flux(collision,t,face,checks):
    """Line-integrate forces between each intersection and its four
    barycentric vertices. Their moments sum to zero at a closed contact.
    """
    if __package__:from .impact_bond import _path
    else:from impact_bond import _path
    matched=getattr(collision,'config',{}).get('commuting',False)
    if matched:
        if __package__:from . import impact_projection
        else:import impact_projection
        _path=impact_projection.path
    m=collision.material
    h=m.mesh.dx
    raw=np.zeros(collision.xyz.shape[:3]+(3,3))
    for s,d in enumerate(checks):
        ids,w,n,lam=d['reaction']
        if not len(lam):continue
        points=(m.xface+t*m.v0[...,0,:]+face[s]).reshape(-1,3)[ids]
        center=np.einsum('ij,ijk->ik',abs(w)*.5,points)
        force=n*lam[:,None]*((1-2*s)/(m.pair.h**2*h**3))
        for k in range(len(lam)):
            for j in range(4):
                _path(raw,center[k],points[k,j],force[k],w[k,j],collision.origin,h)
    return impact_projection.symmetric(raw) if matched else raw
