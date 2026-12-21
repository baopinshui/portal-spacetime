"""Constraint transfer on newly bisected gravity intervals.

All inherited metric and velocity values are immutable. v9 couples the new
planes via the full discrete linearization. Earlier runs use the historical
one-dimensional frozen-symbol initialization.
"""
import zlib
import numpy as np
if __package__:
    from . import constraints,geometry
else:
    import constraints,geometry


def _retract(field,change,ref):
    """Apply the principal correction tangentially in the ADM chart.

    For the pair (g, d_tau g) and regular map F, compute
    F^-1(F(g) + dF[g] change), including the mixed time differential.
    This has the same first variation as adding 'change' componentwise,
    while keeping the lapse and spatial Cholesky diagonals positive.
    """
    if __package__:from . import adm
    else:import adm
    jets=np.stack((field,change),axis=1).reshape(2,10,2,*field.shape[1:])
    bg=np.stack((ref,np.zeros_like(ref)),axis=1)
    a=adm.encode_jets(jets,bg)
    return adm.decode((a[:,:,0]+a[:,:,1]).reshape(field.shape),ref)


def _operators(x,m,h):
    """Lumped L² normal equations for second- and first-derivative details."""
    edges=np.union1d(m-1,m+1)
    dm=(x[edges]-x[edges-1])/h
    dp=(x[edges+1]-x[edges])/h
    left=m[None,:]==edges[:,None]+1
    right=m[None,:]==edges[:,None]-1
    widths=.5*(dm+dp)
    # Lowering the midpoint residual by c adds h c/(4 H_i) at either
    # original endpoint of dual width H_i. Preserve the coarse integral.
    lift=(left|right)*(.25/widths[:,None])
    lap=.5*np.eye(len(m))+lift.T@(widths[:,None]*lift)
    # Momentum sees h D_1 at the endpoints, zero at the new midpoint.
    d=left*(dm/((dm+dp)*dp))[:,None]-right*(dp/((dm+dp)*dm))[:,None]
    grad=np.linalg.solve(d.T@(widths[:,None]*d),d.T*widths)
    return edges,lift,np.linalg.solve(lap,.5*np.eye(len(m))),grad


def _metric_response(g,inv,axis,h,c):
    """Fit the normal energy H = R_0 - beta^i R_i at a new midpoint.

    P = 2 g_0 ⊗ g_0 - g_00 g has trace reversal 2 g_0 ⊗ g_0.
    Its spatial divergence vanishes in the frozen symbol, so the metric
    correction preserves the principal harmonic condition at both old
    endpoints. Its curvature changes (H, M_i) by (alpha², -g_0i) g^nn
    times the second derivative of its scalar coefficient.

    For A = gamma^nn > 0, lambda = g^nn/A, set du = P h² s/(8 alpha² A).
    The midpoint curvature -8 du/h² lowers H by lambda*s. Fit s by
    minimizing (lambda*s-c)² + ((1-lambda)*s)², penalizing the normal
    shift contribution to the symbol. The denominator is at least 1/2,
    |s| <= (1 + sqrt(2)) |c| / 2 and 0 <= lambda*s/c <= 1 for c != 0.
    For zero normal shift the fit is exact. At a null normal g^nn=0
    every harmonic polarization has zero curvature response, so leave
    that energy detail unresolved. The momentum fit remains available.
    """
    n=axis+1
    normal_shift=-inv[n,0]*inv[n,0]/inv[0,0]
    A=inv[n,n]+normal_shift
    lam=inv[n,n]/A
    weight=lam/(lam*lam+(normal_shift/A)**2)
    i,j=np.triu_indices(4)
    pol=2.*g[0,i]*g[0,j]-g[0,0]*g[i,j]
    du=pol*(-inv[0,0]*h*h*weight*c/(8.*A))
    return du,lam*weight


def _velocity_response(g,inv,axis,h,p):
    """Match momentum without changing H and complete the harmonic symbol."""
    n=axis+1
    # Variation of momentum is .5 g^00 (gamma^nk V_ki - delta_ni tr V)
    # for a mixed derivative V=d_n d_t g. Fix the two transverse trace-free
    # data and V_nn in the spatial normal frame. Complete time components
    # from g^0a V_ab = delta_b0 tr_g(V)/2.
    beta=-inv[0,1:]/inv[0,0]
    normal=inv[n,1:]+inv[n,0]*beta
    H=normal[axis]
    e=np.eye(3)[axis,:,None]
    B=2.*h*p/inv[0,0]
    bn=(B*normal).sum(0)/H
    bt=B-e*bn
    dv=np.empty_like(g)
    dv[1:,1:]=(e[None]*bt[:,None]+e[:,None]*bt[None])/H-.5*bn*(
        g[1:,1:]-e[None]*e[:,None]/H)
    dv[0,1:]=dv[1:,0]=(dv[1:,1:]*beta[None]).sum(1)
    dv[0,0]=(beta*dv[0,1:]).sum(0)-bn/inv[0,0]
    return dv[np.triu_indices(4)]


def correct(U,T,info,old_axes):
    """In-place initialization on the inner planes only. Return audit metadata."""
    x,y=axes=tuple(np.asarray(a) for a in info['axes_xy'])
    _,dx,dy,dz=info['spacing']
    D=info['D']
    lo=info['rim']['limits']
    new=[]
    for i,(a,prev,h) in enumerate(zip(axes,old_axes,(dx,dy))):
        j=np.arange(lo[i]+1,len(a)-lo[i]-1)
        mid=(abs(a[j]-a[j-1]-.5*h)<1.e-10*h)&(abs(a[j+1]-a[j]-.5*h)<1.e-10*h)
        new.append(j[mid & ~np.isin(a[j],prev)])
    if [len(m) for m in new]!=info['rim']['added']:
        raise ValueError('inconsistent midpoint list for constraint prolongation')
    if (info.get('continuous') or {}).get('version')==2:
        if __package__:from . import rim_fit
        else:import rim_fit
        return rim_fit.correct(U,T,info,new)
    base,grad=geometry.metric(x[:,None],y[None,:],D)
    maxima=np.zeros(2)
    min_fraction=1.
    pending=[]
    for axis,(h,m) in enumerate(zip((dx,dy),new)):
        if not len(m):continue
        other=1-axis
        edges,lift,lap,proj=_operators(axes[axis],m,h)
        ring=np.arange(U.shape[-1])
        # The active footprint stops before the graded vacuum halo. Both
        # sweeps evaluate the unchanged Hermite state, including crossings.
        idx=np.arange(max(1,lo[other]),len(axes[other])-max(1,lo[other]))
        ids=np.r_[m,edges]
        width=max(1,4096//len(ids))
        all_lines=np.arange(len(idx)*len(ring))
        values=np.empty((20,len(m),len(all_lines)))
        for start in range(0,len(all_lines),width):
            lines=all_lines[start:start+width]
            cross=idx[lines//len(ring)]
            count=len(lines)
            a,b=np.repeat(ids,count),np.tile(cross,len(ids))
            if axis:a,b=b,a
            k=np.tile(lines%len(ring),len(ids))
            g=base[:,:,a,b]+U[:10,a,b,k][constraints._SLOT]
            try:
                np.linalg.cholesky(g[1:,1:].transpose(2,0,1))
                inv=np.linalg.inv(g.transpose(2,0,1)).transpose(1,2,0)
            except np.linalg.LinAlgError as exc:
                raise FloatingPointError('invalid metric at new collar points') from exc
            if not (np.isfinite(g).all() and np.isfinite(inv).all() and np.all(inv[0,0]<0)):
                raise FloatingPointError('invalid metric at new collar points')
            raw=constraints._points(U,T,dx,dy,dz,x,y,D,base,grad,a,b,k,True)[4:]
            # Fit energy as measured by the slice normal. A mixed derivative
            # from the velocity fit contributes delta R_0 = beta^i delta M_i.
            beta=-inv[0,1:]/inv[0,0]
            energy=raw[0]-(beta*raw[1:]).sum(0)
            r=energy.reshape(len(ids),count)
            old=r[len(m):]
            c=lap@(r[:len(m)]-.5*(old[np.searchsorted(edges,m-1)]+old[np.searchsorted(edges,m+1)]))
            end=len(m)*count
            gm,im=g[:,:,:end],inv[:,:,:end]
            du,fraction=_metric_response(gm,im,axis,h,c.ravel())
            min_fraction=min(min_fraction,float(fraction.min()))
            # Only the attained energy correction is lifted to the old
            # endpoints. Its momentum-to-energy ratio is -g_0i/alpha².
            lifted=lift@(c*fraction.reshape(c.shape))
            ratio=g[0,1:,end:]*inv[0,0,end:]
            target=raw[1:,end:]+ratio*lifted.ravel()
            p=-(proj@target.reshape(3,len(edges),count))
            dv=_velocity_response(gm,im,axis,h,p.reshape(3,-1))
            details=np.concatenate([du,dv])
            details=details.reshape(20,len(m),count)
            # At a crossing share the correction between normal symbols.
            details[:,:,np.isin(cross,new[other])]*=.5
            values[:,:,start:start+count]=details
        if not np.all(np.isfinite(values)):raise FloatingPointError('invalid constraint prolongation')
        pending.append((axis,m,idx,values.reshape(20,len(m),len(idx),-1)))
    allowed=np.zeros(U.shape[1:3],bool)
    for axis,m,idx,values in pending:
        np.moveaxis(allowed,axis,0)[m[:,None],idx]=True
    previous=U[:,allowed]
    face=bool(info['rim'].get('face_batch'))
    if face:
        # Add both directional details at a crossing before applying the
        # nonlinear retraction. Batch over only the inserted lines.
        ix,iy=np.nonzero(allowed)
        lookup=np.empty_like(allowed,dtype=int)
        lookup[ix,iy]=np.arange(len(ix))
        delta=np.zeros_like(previous)
        for axis,m,idx,values in pending:
            ids=np.moveaxis(lookup,axis,0)[m[:,None],idx]
            delta[:,ids]+=values
        stride=max(1,16384//U.shape[-1])
        packed=base[np.triu_indices(4)]
        for start in range(0,len(ix),stride):
            u=slice(start,start+stride)
            ref=packed[:,ix[u],iy[u],None]
            U[:,ix[u],iy[u]]=_retract(previous[:,u],delta[:,u],ref)
        del delta
    else:
        for axis,m,idx,values in pending:
            view=np.moveaxis(U,axis+1,1)
            view[:,m[:,None],idx]+=values
    # Measure both plane contributions together at x/y intersections.
    for i in range(20):
        layer=U[i,allowed]
        maxima[i//10]=max(maxima[i//10],float(abs(layer-previous[i]).max(initial=0.)))
    if face:
        # The ADM interpolant covers each entire new plane, whereas the
        # constraint fit covers only its dyadic inner strip.
        for n,m in enumerate(new):
            np.moveaxis(allowed,n,0)[m]=True
    checks=[zlib.crc32(layer[allowed]) for layer in U]
    return dict(method='adm-slice-normal-symbol' if face else 'slice-normal-symbol',
                indices=[a.tolist() for a in new],
                min_energy_fraction=min_fraction,peak_increment=maxima.tolist(),crc32=checks)
