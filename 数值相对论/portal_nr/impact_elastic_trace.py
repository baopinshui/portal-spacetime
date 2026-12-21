"""Ballistic spacetime contact for the three-coordinate surface quadrature.

This module is intentionally independent of RK or GH. For frozen g and Q
the surface particles fly inertially with their actual velocities between
collisions. The other quadrature point and its momentum are unaffected by
an instantaneous impulse. Only the mixed surface and host centroid receive
equal canonical impulses. The material force takes over between events.
"""
import math
import numpy as np
from numba import njit
if __package__:
    from . import impact_inelastic as plastic,impact_contact as ct,impact_material as mat,impact_material_jit as jit
else:
    import impact_inelastic as plastic,impact_contact as ct,impact_material as mat,impact_material_jit as jit

_CACHE=not __package__


@njit(inline='always')
def _triple(a,b,c):
    return ((a[1]*b[2]-a[2]*b[1])*c[0]+(a[2]*b[0]-a[0]*b[2])*c[1]+
            (a[0]*b[1]-a[1]*b[0])*c[2])


@njit
def _roots(a,b,c,d,roots):
    """Real crossings on [0,1]. Horner evaluation, bracket on monotone arcs."""
    # Use every stationary point to bracket the roots, even when both
    # endpoints of the interval are on the same side of the plane.
    def f(t):return ((a*t+b)*t+c)*t+d
    t1,t2=1.,1.
    det=b*b-3.*a*c
    if det>0.:
        q=-b-math.copysign(math.sqrt(det),b)
        if q!=0. and 0.<c/q<1.:t1=c/q
        if a!=0. and 0.<q/(3.*a)<1.:t2=q/(3.*a)
        if t1>t2:t1,t2=t2,t1
    n=0
    lo,flo=0.,d
    for hi in (t1,t2,1.):
        if lo==hi:continue
        fhi=f(hi)
        if flo==0.:
            roots[n]=lo
            n+=1
        if flo*fhi<0.:
            L,H=lo,hi
            z=lo-flo*((hi-lo)/(fhi-flo))
            for _ in range(55):
                value=f(z)
                slope=(3.*a*z+2.*b)*z+c
                if value==0.:break
                if value*flo>0.:L=z
                else:H=z
                if slope!=0.:
                    step=value/slope
                    if abs(step)<1.e-15:break
                    if L<z-step<H:
                        z-=step
                        continue
                z=.5*(L+H)
                if H-L<2.e-15:break
            roots[n]=z
            n+=1
        if hi==1. and fhi==0.:
            roots[n]=1.
            n+=1
        lo,flo=hi,fhi
    return n


@njit(inline='always')
def _outside(i,j,k,ux,uy,uz,vx,vy,vz,wx,wy,wz,margin,edge):
    # Any static separating direction is valid. Keep the full excursion
    # of the moving endpoints by the support of their swept AABBs.
    bound=(abs(i)+abs(j)+abs(k))*margin
    a=ux*i+uy*j+uz*k
    b=vx*i+vy*j+vz*k
    c=wx*i+wy*j+wz*k
    if edge:
        return min(c,c+b)>max(0.,a)+bound or max(c,c+b)<min(0.,a)-bound
    return c>max(0.,a,b)+bound or c<min(0.,a,b)-bound


@njit
def _near(x,a,b,c,d,kind,margin):
    """Plane and edge-normal bounds before solving the moving cubics."""
    edge=kind==2
    ux=x[b,0]-x[a,0]
    uy=x[b,1]-x[a,1]
    uz=x[b,2]-x[a,2]
    second=d if edge else c
    base=c if edge else a
    last=c if edge else d
    vx=x[second,0]-x[base,0]
    vy=x[second,1]-x[base,1]
    vz=x[second,2]-x[base,2]
    wx=x[last,0]-x[a,0]
    wy=x[last,1]-x[a,1]
    wz=x[last,2]-x[a,2]
    nx,ny,nz=uy*vz-uz*vy,uz*vx-ux*vz,ux*vy-uy*vx
    if _outside(nx,ny,nz,ux,uy,uz,vx,vy,vz,wx,wy,wz,margin,edge):return False
    for l in range(3):
        if l==0:dx,dy,dz=ux,uy,uz
        elif l==1:dx,dy,dz=vx,vy,vz
        else:
            if edge:
                # Parallel edges still have a transverse separation.
                f=ux*ux+uy*uy+uz*uz
                z=ux*wx+uy*wy+uz*wz
                i,j,k=f*wx-z*ux,f*wy-z*uy,f*wz-z*uz
                return not _outside(i,j,k,ux,uy,uz,vx,vy,vz,wx,wy,wz,margin,True)
            dx,dy,dz=ux-vx,uy-vy,uz-vz
        i,j,k=ny*dz-nz*dy,nz*dx-nx*dz,nx*dy-ny*dx
        if _outside(i,j,k,ux,uy,uz,vx,vy,vz,wx,wy,wz,margin,edge):return False
    return True


@njit(cache=_CACHE)
def _candidates(x,tri,edges,margin):
    """Swept broad phase using a coordinate light-cone speed bound."""
    n=len(x)//2
    result=np.empty((len(x),5),np.int64)
    count=0
    # 0..2 cover the opposite material branch. 3..6 check a possible
    # self collision of the same side (e.g. the wall against its cap).
    # Shared vertices or edges represent continuity, never self contact.
    for mode in range(7):
        kind=mode if mode<3 else (0 if mode<5 else 2)
        objects=edges if kind==2 else tri
        offset=(n if kind!=1 else 0) if mode<3 else n*((mode-3)%2)
        grid,ptr,js=ct._index(x,objects,offset,margin)
        x0,y0,sx,sy,nx,ny=grid
        seen=np.full(len(objects),-1,np.int64)
        for l in range(len(edges) if kind==2 else n):
            if kind==2:
                l0,l1=edges[l]
                if mode>=3:
                    l0+=offset
                    l1+=offset
            else:
                l0=l1=l+(kind*n if mode<3 else offset)
            left=ct._bin(min(x[l0,0],x[l1,0]),x0,sx,nx)
            right=ct._bin(max(x[l0,0],x[l1,0]),x0,sx,nx)
            bottom=ct._bin(min(x[l0,1],x[l1,1]),y0,sy,ny)
            top=ct._bin(max(x[l0,1],x[l1,1]),y0,sy,ny)
            for iy in range(bottom,top+1):
                for ix in range(left,right+1):
                    k=ix+iy*nx
                    for o in range(ptr[k],ptr[k+1]):
                        j=js[o]
                        if seen[j]==l:continue
                        seen[j]=l
                        # No temporary two-element array per bucket hit.
                        # Only a tiny fraction of these survive the AABB.
                        a,b=objects[j,0]+offset,objects[j,1]+offset
                        c=a if kind==2 else objects[j,2]+offset
                        if mode>=3:
                            if kind==2 and j<=l:continue
                            if l0==a or l0==b or l0==c or l1==a or l1==b or l1==c:continue
                        accept=True
                        for d in range(3):
                            if (max(x[l0,d],x[l1,d])+margin<min(x[a,d],x[b,d],x[c,d]) or
                                    min(x[l0,d],x[l1,d])-margin>max(x[a,d],x[b,d],x[c,d])):
                                accept=False
                                break
                        if not accept:continue
                        if kind==2:
                            if not _near(x,l0,l1,a,b,kind,margin):continue
                        elif not _near(x,a,b,c,l0,kind,margin):continue
                        if count==len(result):
                            larger=np.empty((2*count,5),np.int64)
                            larger[:count]=result
                            result=larger
                        if kind==2:
                            result[count,0]=l0
                            result[count,1]=l1
                            result[count,2]=a
                            result[count,3]=b
                        else:
                            result[count,0]=a
                            result[count,1]=b
                            result[count,2]=c
                            result[count,3]=l0
                        result[count,4]=kind
                        count+=1
    return result[:count]


@njit(cache=_CACHE)
def _when(x,v,dt,h,axis,weights,normal,sustain=False,pressing=False):
    a,b,c,d,kind=h
    U=x[b]-x[a]
    V=x[d]-x[c] if kind==2 else x[c]-x[a]
    W=x[c]-x[a] if kind==2 else x[d]-x[a]
    dU=(v[b]-v[a])*dt
    dV=(v[d]-v[c] if kind==2 else v[c]-v[a])*dt
    dW=(v[c]-v[a] if kind==2 else v[d]-v[a])*dt
    roots=np.empty(4)
    C0=_triple(U,V,W)
    C1=_triple(dU,V,W)+_triple(U,dV,W)+_triple(U,V,dW)
    C2=_triple(dU,dV,W)+_triple(U,dV,dW)+_triple(dU,V,dW)
    C3=_triple(dU,dV,dW)
    if dt>0. and C0==C1==C2==C3==0.:return 2.
    if sustain:
        # Last resolved side of the plane, even for a feature that has
        # never received an impulse. Another constraint can land it on
        # the plane exactly. A chart-wide up vector is ambiguous there.
        NN=np.cross(U,V)
        length=math.sqrt(jit._dot(NN,NN))
        if length and (abs(C0)>2.e-17*length or (C0!=0. and jit._dot(axis,axis)==0.)):
            axis[:]=math.copysign(1./length,-C0 if kind==0 else C0)*NN
    # Include a start that is within roundoff of the plane. The approach
    # test below eliminates the outgoing side of a just-processed event.
    n=_roots(C3,C2,C1,C0,roots) if dt>0. else 0
    for j in range(-1,n):
        t=0. if j<0 else roots[j]
        u,vv,w=U+t*dU,V+t*dV,W+t*dW
        N=np.cross(u,vv)
        norm=math.sqrt(jit._dot(N,N))
        if norm==0.:continue
        if j<0 and abs(C0)>2.e-17*norm:continue
        N/=norm
        p=jit._dot(np.cross(w,vv),N)/norm
        q=jit._dot(np.cross(u,w),N)/norm
        if kind==2:
            if min(p,1.-p,-q,1.+q)<-5.e-12:continue
            weights[0],weights[1],weights[2],weights[3]=p-1.,-p,1.+q,-q
        else:
            if min(1.-p-q,p,q)<-5.e-12:continue
            sg=1.-2.*kind
            weights[0],weights[1],weights[2],weights[3]=(1.-p-q)*sg,p*sg,q*sg,-sg
        if jit._dot(N,axis)<0.:N*=-1.
        speed=0.
        for k in range(4):speed+=weights[k]*jit._dot(N,v[h[k]])
        # Away from an initial coincidence a simple plane root is a
        # crossing from the currently occupied side. This remains true
        # after a wall has rotated past any common projection plane.
        if t>0. and abs(C0)>2.e-17*norm and speed>0.:
            speed=-speed
            N*=-1.
        if speed< -2.e-13:
            normal[:]=N
            return t
        # During a solve at a fixed instant re-evaluate the supported
        # trajectory with the changed velocity before starting a new
        # free flight. A genuinely departing feature gets no such load.
        if sustain and j<0 and (speed<=2.e-13 or pressing):
            # A sliding active constraint can curve inward even at zero
            # initial normal velocity. With the current contact arms W,
            # sum W X=0. At fraction f of the remaining drift, the signed
            # separation is f*dt times sum W v projected onto the *new*
            # normal. The unnormalised speed is exactly quadratic in f.
            # Its minimum includes a possible interior extremum. Keep
            # the current arms to conserve angular momentum exactly.
            rel=weights[0]*v[a]+weights[1]*v[b]+weights[2]*v[c]+weights[3]*v[d]
            b1=np.cross(dU,V)+np.cross(U,dV)
            b2=np.cross(dU,dV)
            sg=1. if jit._dot(N,np.cross(U,V))>=0. else -1.
            linear=sg*jit._dot(rel,b1)
            quad=sg*jit._dot(rel,b2)
            f=1.
            if quad>0. and -2.*quad<linear<0.:f=-.5*linear/quad
            if f*(linear+f*quad)<0.:
                forward=sg*np.cross(U+f*dU,V+f*dV)
                length=math.sqrt(jit._dot(forward,forward))
                if length>0. and jit._dot(N,forward)>0. and jit._dot(rel,forward)<-2.e-13*length:
                    normal[:]=forward/length
                    return 0.
    return 2.


@njit(cache=_CACHE)
def _impulse(P,G,D,B,R,vol,weights,normal):
    """Solve H(P+J W n / vol)-H(P)=0 for the positive normal impulse.

    mass and momenta include the sign of the phase; the Numba inversion
    here receives the sign-normalized data. For tiny impulses use the
    exact discrete kinetic-energy derivative of each material point.
    """
    velocity,h=jit._kinematics(G,P,D,B,R)
    e=np.empty((4,3))
    slope=0.
    approach=0.
    limit=0.
    outward_limit=0.
    for i in range(4):
        for k in range(3):
            e[i,k]=normal[k]*weights[i]/vol[i]
        approach+=jit._dot(normal,velocity[i])*weights[i]
        g=G[i,1:,1:].copy()
        tangent=g@velocity[i]+G[i,1:,0]
        # Positive form of Sherman-Morrison. Do not subtract two nearly
        # equal compliances when the incoming Lorentz factor is large.
        M=D[i]+(R[i]/h[i])*g
        I=np.empty((3,3))
        jit._inv(M,I,True)
        r=h[i]**3/R[i]
        y=I@tangent
        a=jit._dot(e[i],y)/(r+jit._dot(tangent,y))
        d=e[i]-a*tangent
        slope+=(jit._dot(d,I@d)+r*a*a)*vol[i]
        if weights[i]!=0.:
            # H is a Legendre supremum. A trial velocity on the outgoing
            # light cone gives H(P+J e)-H(P) >= J*e.v_trial - cost.
            # Unlike the tangent estimate O(Gamma^3) in a head-on hit,
            # this bound grows as O(Gamma), the size of the impulse.
            # Only the trial in the supremum is null. No input or result
            # of the material dynamics is ever put on the light cone.
            a2,_=jit._adm(G[i],I,d)
            ray=I@normal
            orient=math.copysign(math.sqrt(a2/jit._dot(normal,ray)),weights[i])
            trial=ray*orient-d
            outward_limit+=weights[i]*jit._dot(normal,trial)
            dv=trial-velocity[i]
            cost=jit._dot(dv,D[i]@dv)+(R[i]/h[i])*(h[i]**2+jit._dot(dv,g@dv))
            limit+=.5*vol[i]*cost
    if not approach<0.:raise ArithmeticError('inactive collision impulse')
    J=-2.*approach/slope
    if J*outward_limit>limit:J=limit/outward_limit
    low,high=0.,np.inf
    works=np.empty(4)
    for _ in range(45):
        w,proper=jit._kinematics(G,P+e*J,D,B,R)
        defect=0.
        outward=0.
        for i in range(4):
            dv=w[i]-velocity[i]
            avg=.5*(w[i]+velocity[i])
            gd=0.
            t=proper[i]
            for k in range(3):
                gd+=dv[k]*jit._dot(G[i,k+1,1:],dv)
            dgamma=(h[i]-t)/(t*h[i])
            works[i]=jit._dot(normal,avg)*weights[i]+.25*R[i]*vol[i]/J*dgamma*((t-h[i])**2+gd)
            defect+=works[i]
            outward+=jit._dot(normal,w[i])*weights[i]
        if abs(defect)<1.e-13 and outward>0.:return J,w,defect,J*works
        if defect<0.:low=J
        else:high=J
        target=J*(1.-defect/(outward-defect)) if outward>defect else -1.
        if not (low<target<high):target=.5*(low+high) if high<np.inf else 2.*J
        J=target
    raise ArithmeticError('normal impulse failed energy balance')


@njit(inline='always')
def all_same(row,half):
    return ((row[0]<half)==(row[1]<half) and (row[0]<half)==(row[2]<half)
            and (row[0]<half)==(row[3]<half))


@njit(cache=_CACHE)
def _flight(x,v,dt,items,axis,P,G,D,B,R,vol,earned=None,history=None,counts=None):
    # Only a collision touching one of the same four vertices can change
    # a scheduled event. Store its absolute clock on this fixed drift.
    count=len(items)
    clocks=np.empty(count)
    normal=np.empty((count,3))
    arms=np.empty((count,4))
    # A folded sheet can be hit from either direction in the incident
    # coordinates. A just-processed zero-gap pair keeps its *physical*
    # collision orientation. Reorienting by the original chart normal
    # would reflect it a second time and undo the first impulse.
    outward=np.empty_like(normal)
    outward[:]=axis
    # Incidence lists avoid an all-candidates search after every impulse.
    ptr=np.zeros(len(x)+1,np.int64)
    for j in range(count):
        for a in range(4):ptr[items[j,a]+1]+=1
    for a in range(len(x)):ptr[a+1]+=ptr[a]
    cursor=ptr.copy()
    adj=np.empty(4*count,np.int64)
    seen=np.zeros(count,np.int64)
    hits=np.zeros(count,np.int64)
    last=np.full(count,-1.)
    for j in range(count):
        for a in range(4):
            l=items[j,a]
            adj[cursor[l]]=j
            cursor[l]+=1
        if history is not None and jit._dot(history[j],history[j])>0.:
            outward[j]=history[j]
        elif history is not None:
            half=len(x)//2
            if all_same(items[j],half):outward[j,:]=0.
        clocks[j]=dt*_when(x,v,dt,items[j],outward[j],arms[j],normal[j],earned is not None)
    events=0
    t=0.
    initial=x.copy()
    integrated=np.zeros_like(x)
    impulse=np.zeros_like(x)
    records=np.empty((64,53))
    err=0.
    vmax=0.
    while count:
        k=clocks.argmin()
        s=clocks[k]
        if s>dt:break
        if events>=max(4*count,512):
            raise ArithmeticError('persistent multi-vertex contact')
        if len(records)==events:
            more=np.empty((2*events,53))
            more[:events]=records
            records=more
        ids=items[k,:4].copy()
        if s!=t:
            for l in range(len(x)):
                for a in range(3):
                    inc=(s-t)*v[l,a]
                    integrated[l,a]+=inc
                    # Do not repeatedly add small increments to absolute
                    # coordinates on faraway, unrelated contact islands.
                    x[l,a]=initial[l,a]+integrated[l,a]
        t=s
        if counts is not None:
            if hits[k]==0:
                counts[0]+=1
                if t==0. and history is not None and jit._dot(history[k],history[k])>0.:
                    counts[1]+=1
            elif t==last[k]:counts[2]+=1
            else:counts[3]+=1
        last[k]=t
        hits[k]+=1
        if earned is None:
            J,w,error,work=_impulse(P[ids],G[ids],D[ids],B[ids],R[ids],vol[ids],arms[k],normal[k])
        else:
            J,w,error,work,dR=plastic.impulse(P[ids],G[ids],D[ids],B[ids],R[ids],vol[ids],arms[k],normal[k])
            for i in range(4):
                R[ids[i]]+=dR[i]
                earned[ids[i]]+=dR[i]
        records[events,25:37]=v[ids].reshape(12)
        records[events,37:49]=w.reshape(12)
        records[events,49:53]=work
        err=max(err,abs(error))
        for i in range(4):
            l=ids[i]
            for b in range(3):
                z=arms[k,i]*normal[k,b]*J
                P[l,b]+=z/vol[l]
                impulse[l,b]+=z
                v[l,b]=w[i,b]
            vmax=max(vmax,math.sqrt(jit._dot(v[l],v[l])))
        records[events,:4]=ids
        records[events,4:8]=arms[k]
        records[events,8:11]=normal[k]
        records[events,11]=J
        records[events,12]=t
        records[events,13:25]=x[ids].reshape(12)
        outward[k]=normal[k]
        if history is not None:history[k]=normal[k]
        events+=1
        clocks[k]=2.*dt
        for l in ids:
            for m in range(ptr[l],ptr[l+1]):
                j=adj[m]
                if seen[j]==events:continue
                seen[j]=events
                fraction=_when(x,v,dt-t,items[j],outward[j],arms[j],normal[j],
                               earned is not None,last[j]==t)
                clocks[j]=t+(dt-t)*fraction if fraction<=1. else 2.*dt
    if history is not None:
        for j in range(count):
            if not hits[j]:history[j]=outward[j]
    integrated+=(dt-t)*v
    return integrated,impulse,records[:events],err,vmax


BETA=.25


def _memory(mesh,pairs,previous):
    """Persistent orientation of a touching pair in material coordinates.

    Do not lock a pair or force it to stay closed. An approaching root
    away from the plane computes its own orientation as before. Labels
    are relative to the initial cut, including after chart growth.
    """
    keys=np.empty((len(pairs),13),np.int64)
    shape=mesh.surface[1:]
    for d,z in enumerate(np.unravel_index(pairs[:,:4],shape)):
        keys[:,d:12:3]=z-(0,mesh.wall,mesh.negative)[d]
    keys[:,12]=pairs[:,4]
    history=np.zeros((len(pairs),3))
    if previous:
        bank={tuple(row[:13]):row[13:] for row in previous}
        for i,key in enumerate(keys.tolist()):
            normal=bank.get(tuple(key))
            if normal is not None:history[i]=normal
    return keys,history


def _carry(keys,history,pairs,x,*,distance=2.e-17):
    ids=np.flatnonzero(history.any(axis=1))
    if not len(ids):return []
    # Drop released features. Signed distances use the geometric normal
    # of this slice, not the convected pressure direction.
    a,b,c,d=x[pairs[ids,:4]].transpose(1,0,2)
    edge=pairs[ids,4,None]==2
    n=np.cross(b-a,np.where(edge,d-c,c-a))
    w=np.where(edge,c-a,d-a)
    norm=np.linalg.norm(n,axis=1)
    u=b-a
    v=np.where(edge,d-c,c-a)
    p=mat._dot(np.cross(w,v),n)
    q=mat._dot(np.cross(u,w),n)
    area2=norm**2
    tol=5.e-12*area2
    # Keep the last orientation across the roundoff in reconstructing
    # x from (D,slip) on the next slice. This affects only the cache.
    # An open gap still requires an actual root before applying force.
    ulp=32*np.finfo(float).eps*np.maximum.reduce([abs(a),abs(b),abs(c),abs(d)]).sum(axis=1)
    touch=((abs(mat._dot(n,w))<=(distance+ulp)*norm)&(norm>0.)&(p>=-tol)&(p<=area2+tol)&
           np.where(edge[:,0],(q<=tol)&(q>=-area2-tol),(q>=-tol)&(p+q<=area2+tol)))
    sel=ids[touch]
    return [k+n for k,n in zip(keys[sel].tolist(),history[sel].tolist())]


def drift(m,t,step,face,g,q,P,pi,axis,*,centers=None,velocity=None,face_heat=None):
    """Average face velocity, impulse per cell label volume and event list."""
    if not (step>0. and t+step>t):raise ValueError('need a forward ballistic interval')
    shape=m.mesh.surface
    A=P[...,0,:]+3.*pi
    Z=np.empty(shape+(3,))
    dP=np.empty_like(Z)
    checks=[]
    memory=getattr(m,'contact_memory',[[],[]])
    next_memory=[[],[]]
    x=m.xface+t*m.v0[...,0,:]
    mass=mat.mass_terms(g[...,0,:,:],q[...,0,:,:],m.w[...,0],m.c[...,0,:],m.sgn[...,0],heat=face_heat)
    V=mat.invert(g[...,0,:,:],A,*mass)-m.vround[...,0,:]
    vol=np.ascontiguousarray(BETA*m.vol[...,0].ravel())
    for j,sgn in enumerate((1.,-1.)):
        G=np.ascontiguousarray(g[j,...,0,:,:].reshape(-1,4,4))
        D,R,F=mass
        D=np.ascontiguousarray((sgn*D[j]).reshape(-1,3,3))
        R=np.ascontiguousarray((sgn*R[j]).reshape(-1,3))
        F=np.ascontiguousarray((sgn*F[j]).ravel())
        p=np.ascontiguousarray((sgn*A[j]).reshape(-1,3))
        xx=(x+face[j]).reshape(-1,3)
        v=V[j].copy().reshape(-1,3)
        gamma,gi,beta,a2,_=mat._metric(G)
        c=np.max(np.abs(beta)+np.sqrt(a2[:,None]*np.diagonal(gi,axis1=-2,axis2=-1)))
        pairs=_candidates(xx,*m.top,2.*step*c+1.e-14)
        earned=None if face_heat is None else np.zeros(len(v))
        counts=np.zeros(4,np.int64) if earned is not None else None
        if not len(pairs):
            Z[j]=V[j]
            dP[j]=0.
            events=np.empty((0,53))
            peak,err=0.,0.
        else:
            history=None
            if earned is not None:keys,history=_memory(m.mesh,pairs,memory[j])
            integrated,impulse,events,err,peak=_flight(xx,v,step,pairs,axis,p,G,D,R,F,vol,earned,history,counts)
            if history is not None:
                next_memory[j]=_carry(keys,history,pairs,(x+face[j]).reshape(-1,3)+integrated)
            # Exact zero drift for an untouched incoming cell.
            Z[j]=integrated.reshape(Z[j].shape)/step
            quiet=np.ones(len(v),bool)
            quiet[events[:,:4].astype(np.int64)]=False
            quiet=quiet.reshape(shape[1:])
            Z[j][quiet]=V[j][quiet]
            dP[j]=(sgn*BETA*impulse/vol[:,None]).reshape(dP[j].shape)
        ids=events[:,:4].astype(np.int64)
        magnitude=events[:,11]
        norm=events[:,8:11]
        lower=np.sum(events[:,4:8]*(ids<len(v)//2),axis=1)
        own=(ids.min(axis=1)>=len(v)//2)|(ids.max(axis=1)<len(v)//2)
        lower[own]=0.
        stats=dict(events=events[:,:25],error=err,impulse=sgn*float((lower*magnitude)@norm[:,2])/m.pair.h**2,
                   same_side=own,
                   event_in=events[:,25:37].reshape(-1,4,3),event_out=events[:,37:49].reshape(-1,4,3),
                   event_work=sgn*events[:,49:]/m.pair.h**2,
                   transfer=dP[j],
                   max_speed=max(peak,float(np.linalg.norm(V[j],axis=-1).max())))
        if centers is not None:
            # At a collision the surface velocity jumps, but the speed
            # of quadrature B stays fixed over this ballistic drift.
            # Recover the actual centroid at *that* time, including all
            # earlier collisions. Neither the previous nor next frame
            # is an acceptable surrogate for the application points.
            tau=events[:,12,None,None]
            front=events[:,13:25].reshape(-1,4,3)
            initial=(x+face[j]).reshape(-1,3)[ids]
            bulk=centers[j].reshape(-1,3)[ids]
            other=(velocity[j]-BETA*V[j]).reshape(-1,3)[ids]
            stats['event_centers']=bulk+tau*other+BETA*(front-initial)
            raw=sgn*events[:,4:8,None]*(norm*magnitude[:,None])[:,None,:]
            stats['event_forces']=mat._mv(gi[ids],raw)
        if earned is not None:
            stats.update(heat_gain=earned.reshape(shape[1:]),contact_counts=counts)
        checks.append(stats)
    if face_heat is not None:m.contact_memory=next_memory
    return Z,dP,checks


def seed(m,thermal=False):
    state=(np.zeros_like(m.p0),np.zeros_like(m.p0),
            np.zeros(m.mesh.surface+(3,)),np.zeros(m.mesh.surface+(3,)))


    if thermal:m.contact_memory=[[],[]]
    if thermal:return state+(np.zeros(m.mesh.shape),np.zeros(m.mesh.surface))
    return state


def stored(m,state):
    """Proper internal energy per phase before conversion by pair.h**2."""
    e,face=state[4:]
    return ((e*m.vol).sum(axis=(1,2,3,4))+
            BETA*((face-e[...,0])*m.vol[...,0]).sum(axis=(1,2,3)))


def constitutive(m,g,q,P,pi,heat=None,face_heat=None):
    if __package__:from . import impact_trace as tr
    else:import impact_trace as tr
    v,a=mat.canonical(g,q,P,m.w,m.c,m.sgn,m.vround,heat=heat)
    H=mat._dot(P,v)-a.L
    jump=np.zeros_like(pi)
    if (heat is None)!=(face_heat is None):raise ValueError('incomplete thermal state')
    if pi.any() or (heat is not None and not np.array_equal(heat[...,0],face_heat)):
        G,q0=g[...,0,:,:],q[...,0,:,:]
        args=m.w[...,0],m.c[...,0,:],m.sgn[...,0]
        def point(p,e):
            V,F=mat.canonical(G,q0,p,*args,m.vround[...,0,:],heat=e)
            return V,F,mat._dot(p,V)-F.L
        A,first,Ha=point(P[...,0,:]+3.*pi,face_heat)
        B,second,Hb=point(P[...,0,:]-pi,None if heat is None else heat[...,0])
        v[...,0,:]=tr._mean(A,B)
        for y,x1,x2 in zip(a,first,second):
            rank=x1.ndim-pi.ndim+1
            y[(...,0)+(slice(None),)*rank]=tr._mean(x1,x2)
        H[...,0]=tr._mean(Ha,Hb)
        jump=A-B
    return v,a,H,jump


def stage(m,t,state,origin,u):
    D,dP,s,pi=state[:4]
    g,dg,xx,xyz=m.metric(t,D,u,origin)
    face=D[...,0,:]+s
    Q=m.q0+m.gradient(D,face)
    P=m.p0+dP
    v,a,H,jump=constitutive(m,g,Q,P,pi,*state[4:])
    force,surface=m.volume_force(a,dg)
    # Balanced surface reference evaluated in the same arithmetic order.
    f0=-((m.ref.dQ[...,0,:,:]@m.hat[...,0,:,:].swapaxes(-1,-2))*
         m.vol[...,0,None,None])[...,2]/m.widths[0]
    f=force-m.force0
    dpi=(surface-f0)/m.vol[...,0,None]
    f[...,0,:]+=dpi
    H0=mat._dot(m.p0,m.v0)-m.ref.L
    E=(m.vol*(H-H0+mat._dot(m.force0,D))).sum(axis=(2,3,4))
    E+=mat._dot(f0,face).sum(axis=(2,3))
    norm=(m.vol*abs(H0)).sum(axis=(2,3,4))
    rate,_,_,_=mat.mesh_rates(m,g,Q,v)
    return (v-m.v0,f,.75*jump,dpi),(face,g,Q,P),rate,E.sum(axis=1)/norm.sum(axis=1)


@njit(inline='always')
def _adjacent_faces(links,a,b,c,d,e):
    """Different boundary faces of one certified trilinear corner cell.

    A surface node lies in either of two periodic cells. Zero denotes
    no cell. Bits 1 and 2 mark the two faces away from their common lip.
    """
    if (links[a,2]|links[b,2]|links[c,2]|links[d,2]|links[e,2])!=3:return False
    for j in range(2):
        k=links[a,j]
        if (k and (k==links[b,0] or k==links[b,1]) and
            (k==links[c,0] or k==links[c,1]) and
            (k==links[d,0] or k==links[d,1]) and
            (k==links[e,0] or k==links[e,1])):return True
    return False


@njit(inline='always')
def _piercing_depth(x,a,b,p,q,r):
    """The common rejection path needs only the signs of two distances.

    Keep the triangle normal and both offsets in scalars. The old
    construction of five 3-vectors (including a generic np.cross)
    allocated even for coplanar triangle/edge neighbours.
    """
    u=(x[q,0]-x[p,0],x[q,1]-x[p,1],x[q,2]-x[p,2])
    v=(x[r,0]-x[p,0],x[r,1]-x[p,1],x[r,2]-x[p,2])
    cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
    h=math.sqrt(jit._dot(cross,cross))
    if not h>0.:raise ArithmeticError('collapsed material triangle')
    n=(cross[0]/h,cross[1]/h,cross[2]/h)
    A=(x[a,0]-x[p,0],x[a,1]-x[p,1],x[a,2]-x[p,2])
    B=(x[b,0]-x[p,0],x[b,1]-x[p,1],x[b,2]-x[p,2])
    L=jit._dot(A,n)
    R=jit._dot(B,n)
    if L*R>=0.:return 0.
    w=((R*A[0]-L*B[0])/(R-L),(R*A[1]-L*B[1])/(R-L),(R*A[2]-L*B[2])/(R-L))
    e1=_triple(w,v,n)
    e2=_triple(u,w,n)
    e3=h-e1-e2
    if min(e1,e2,e3)<=0.:return 0.
    # Minimum separating translation for an edge and triangle. A
    # near-parallel incidence can amplify roundoff by 1/sin θ. Measure
    # the three edge/edge separations directly in 3-D as well.
    depth=min(abs(L),abs(R))
    edge=(x[b,0]-x[a,0],x[b,1]-x[a,1],x[b,2]-x[a,2])
    for k in range(3):
        other=u if k==0 else (v if k==1 else (v[0]-u[0],v[1]-u[1],v[2]-u[2]))
        direction=(edge[1]*other[2]-edge[2]*other[1],edge[2]*other[0]-edge[0]*other[2],
                   edge[0]*other[1]-edge[1]*other[0])
        size=math.sqrt(jit._dot(direction,direction))
        if size>0.:
            rel=A if k<2 else (x[a,0]-x[q,0],x[a,1]-x[q,1],x[a,2]-x[q,2])
            depth=min(depth,abs(jit._dot(direction,rel))/size)
    return depth


@njit(cache=_CACHE,nogil=True)
def _cross_depth(x,tri,edges,start,target,links=None,hits=None):
    """Depth of an edge intersecting the relative interior of a triangle.

    A proper crossing requires vertices strictly on opposite sides of the
    target plane. At touching vertex/face or edge/edge contacts the depth
    or an inward barycentric distance is exactly zero.
    """
    grid,ptr,indices=ct._index(x,tri,target,1.e-14)
    x0,y0,sx,sy,nx,ny=grid
    seen=np.full(len(tri),-1,np.int64)
    worst=0.
    for l in range(len(edges)):
        a,b=edges[l,0]+start,edges[l,1]+start
        left=ct._bin(min(x[a,0],x[b,0]),x0,sx,nx)
        right=ct._bin(max(x[a,0],x[b,0]),x0,sx,nx)
        bottom=ct._bin(min(x[a,1],x[b,1]),y0,sy,ny)
        top=ct._bin(max(x[a,1],x[b,1]),y0,sy,ny)
        for iy in range(bottom,top+1):
            for ix in range(left,right+1):
                k=ix+iy*nx
                for o in range(ptr[k],ptr[k+1]):
                    j=indices[o]
                    if seen[j]==l:continue
                    seen[j]=l
                    p,q,r=tri[j,0]+target,tri[j,1]+target,tri[j,2]+target
                    if p==a or p==b or q==a or q==b or r==a or r==b:continue
                    hit=True
                    for d in (2,0,1):
                        if (max(x[a,d],x[b,d])<min(x[p,d],x[q,d],x[r,d]) or
                            min(x[a,d],x[b,d])>max(x[p,d],x[q,d],x[r,d])):
                            hit=False
                            break
                    if not hit:continue
                    if links is not None and _adjacent_faces(links,a,b,p,q,r):continue
                    distance=_piercing_depth(x,a,b,p,q,r)
                    if hits is not None and distance>0.:
                        hits.append((a,b,p,q,r,distance))
                    worst=max(worst,distance)
    return worst


def gap(m,side):
    """Cross-audit disjoint surfaces, also when no common graph exists.

    The incoming order at t=0 and continuous event tracking determine
    which side each solid occupies. The 3-D audit looks for actual cuts
    of both surfaces, including possible nonadjacent self intersections.
    """
    if __package__:from . import impact_trace as tr
    else:import impact_trace as tr
    x=np.ascontiguousarray(side.reshape(-1,3))
    if not np.isfinite(x).all():raise ArithmeticError('invalid material surface')
    # Both sets of faces can turn through vertical. The transverse
    # radii of the outer pair have opposite orientations, just like
    # the two sides of the throat. Try the unrotated lab frame first
    # there. A projection failure is distinct from a collapsed face.
    try:
        X=tr._wall_coordinates(side,m.top[0],m.mesh.angle if m.mesh.wall else 0.)
    except tr.NoCommonGraph as err:
        n=len(x)//2
        a,b,c=x.reshape(2,n,3)[:,m.top[0]].transpose(2,0,1,3)
        if not np.all(np.any(np.cross(b-a,c-a)!=0.,axis=-1)):
            raise ArithmeticError('collapsed material triangle') from err
        return -max(_cross_depth(x,*m.top,s,t) for s in (0,n) for t in (0,n))
    _,_,normal,dist=ct.overlay(X,m.top)
    return float((dist/np.linalg.norm(normal,axis=1)).min(initial=0.))


def _drift(m,t,state,step,K,aux):
    if __package__:from . import impact_oblique as ob
    else:import impact_oblique as ob
    face,g,Q,P,pi=aux
    base=m.x[...,0,:]+t*m.v0[...,0,:]+state[0][...,0,:]
    velocity=K[0][...,0,:]+m.v0[...,0,:]
    V,impulse,checks=drift(m,t,step,face,g,Q,P,pi,ob.rotation(m)[2],centers=base,velocity=velocity,
                           face_heat=state[5] if len(state)==6 else None)
    delta=(V-(K[0][...,0,:]+m.v0[...,0,:]+K[2]))
    nextstate=tuple(x+step*k for x,k in zip(state,K))
    D,dP,slip,rel=nextstate
    D[...,0,:]+=step*BETA*delta
    slip+=step*(1.-BETA)*delta
    dP[...,0,:]+=impulse
    rel+=impulse
    x=m.xface+(t+step)*m.v0[...,0,:]+D[...,0,:]+slip
    for side,report in zip(x,checks):
        minimum=gap(m,side)
        if minimum<-1.e-8*m.mesh.depth:raise ArithmeticError(f'penetration {minimum}')
        report['gap']=minimum
    if len(state)==6:
        nextstate+=(state[4],state[5]+np.stack([row['heat_gain'] for row in checks]))
    return nextstate,checks


def first(m,t,state,step,K1,aux1):
    """True half-time state. K1 contains the two smooth canonical rates."""
    return _drift(m,t,state,.5*step,K1,(*aux1,state[3]))


def second(m,t,state,step,mid,K2,aux2,origin,u_end,checks1):
    """Trapezoidal positions and midpoint momenta, with ballistic impacts.

    The free end gradient only estimates the kinetic coefficients of the
    second drift. It is never used for contact, stress, or output data.
    """
    h=.5*step
    D,dP,s,pi=mid[:4]
    d=D+h*K2[0]
    face=d[...,0,:]+(s+h*K2[2])
    Q=m.q0+m.gradient(d,face)
    if np.min(mat._inverse(Q)[1]*m.orientation)<=0.:
        raise ArithmeticError('inverted predictor volume')
    g=m.metric(t+step,d,u_end,origin,value_only=True)
    # Impulses are determined by the same four legs as the drift, and
    # their barycentric sum is the full canonical change of momentum.
    # first() records that increment without differencing two large
    # momenta. No collision event may be applied twice.
    before=(D,state[1]+step*K2[1],s,state[3]+step*K2[3])+mid[4:]
    transfer=np.stack([k['transfer'] for k in checks1])
    before[1][...,0,:]+=transfer
    before[3][:]+=transfer
    P=m.p0+before[1]
    heat,surface=mid[4:] if len(mid)==6 else (None,None)
    v=mat.velocity(g,Q,P,m.w,m.c,m.sgn,heat=heat)-m.vround
    args=(m.w[...,0],m.c[...,0,:],m.sgn[...,0])
    def velocity(p,e):
        return mat.velocity(g[...,0,:,:],Q[...,0,:,:],p,*args,heat=e)-m.vround[...,0,:]
    a=velocity(P[...,0,:]+3.*before[3],surface)
    b=velocity(P[...,0,:]-before[3],None if heat is None else heat[...,0])
    v[...,0,:]=b+BETA*(a-b)
    K=(v-m.v0,np.zeros_like(dP),.75*(a-b),np.zeros_like(pi))
    return _drift(m,t+h,before,h,K,(aux2[0],g,Q,P,before[3]))


def advance(m,t,state,origin,u,end,cfl=.12,dt_max=np.inf,*,heat_rate=.25,heat_length=None):
    K1,aux1,r,energy=stage(m,t,state,origin,u)
    step=min(end-t,cfl/r,dt_max)
    mid,L=first(m,t,state,step,K1,aux1)
    K2,aux2,_,_=stage(m,t+.5*step,mid,origin,u)
    nextstate,R=second(m,t,state,step,mid,K2,aux2,origin,u,L)
    thermal={}
    if len(state)==6:
        if __package__:from .impact_heat_wave import wave
        else:from impact_heat_wave import wave
        thermal['impact_heat']=stored(m,nextstate)-stored(m,state)
        nextstate,thermal['waves']=wave(m,t+step,nextstate,origin,u,step,heat_rate,length=heat_length)
    checks=L+R
    return nextstate,dict(dt=step,gap=min(k['gap'] for k in checks),
            events=[len(k['events']) for k in checks],
            J=np.array([x['impulse']+y['impulse'] for x,y in zip(L,R)]),
            peak=max(k['max_speed'] for k in checks),error=max(k['error'] for k in checks),energy=energy,**thermal)


def grouped_forces(report):
    """One bond per common contact at a given instant and phase.

    Local pressure iterations have identical times and application
    points. Keep the full work/velocity ledger for audits, but only
    deposit the vector sum through the expensive metric stencil.
    """
    ev=report['events']
    F=report['event_forces']
    centers=report['event_centers']
    if len(ev)<2 or 'contact_counts' not in report or not report['contact_counts'][2]:
        return ev,F,centers
    keys=ev[:,[0,1,2,3,12]]
    _,first,groups=np.unique(keys,axis=0,return_index=True,return_inverse=True)
    # The incoming root and the pressure solve have distinct floating
    # point evaluations of the same barycentric coordinates. Retain a
    # separate path in the ill-conditioned case.
    if np.max(abs(ev[:,4:8]-ev[first[groups.ravel()],4:8]))>128.*np.finfo(float).eps:
        keys=np.column_stack((keys,ev[:,4:8]))
        _,first,groups=np.unique(keys,axis=0,return_index=True,return_inverse=True)
    total=np.zeros((len(first),4,3))
    np.add.at(total,groups.ravel(),F)
    return ev[first],total,centers[first]


def impulse_flux(c,t,state,step,checks1,checks2=None):
    """Bond stress of instantaneous impacts, averaged over the given interval.

    Every impulse is applied at one spacetime point, then routed back to
    the physical centroid of each receiving label. The endpoint virial is
    restored because path() accumulates a difference from its start.
    """
    if __package__:from . import impact_projection as proj,impact_trace as tr,impact_bond as bond
    else:import impact_projection as proj,impact_trace as tr,impact_bond as bond
    h=c.mesh.dx
    raw=np.zeros(c.xyz.shape[:3]+(3,3))
    if step<=0.:raise ValueError('need the duration of the impulse average')
    matched=c.config.get('commuting',False)
    path=proj.path if matched else bond._path
    reports=[k for k in checks1+([] if checks2 is None else checks2) if len(k['events'])]
    if not reports:return raw
    ev,forces,centers=(np.concatenate(a) for a in zip(*(grouped_forces(k) for k in reports)))
    verts=ev[:,13:].reshape(-1,4,3)
    contact=.5*np.einsum('ij,ijk->ik',abs(ev[:,4:8]),verts)
    y=np.repeat(contact,4,axis=0)
    x=centers.reshape(-1,3)
    F=-forces.reshape(-1,3)/(step*h**3*c.pair.h**2)
    tr._paths(path,raw,x,y,F,c.origin,h)
    if matched:raw=proj.symmetric(raw)
    point=np.zeros((len(x),4,4))
    point[:,1:,1:]=mat._outer(F,y-x)
    grid=np.zeros(c.xyz.shape[:3]+(4,4))
    c.scatter(grid,x,h,c.origin,point)
    return raw+grid[...,1:,1:]
