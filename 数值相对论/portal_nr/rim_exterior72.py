"""Resample just the missing collar rim from a v7.2 exterior frame, CPU only.

This is a postprocessing operation. Values on the original chart, including
its halo, are copied unchanged. Cartesian interpolation follows atlas_replay:
cubic coarse field plus cubic fine-grid detail in native coordinates, then
pull back the physical metric and its time derivative with the fixed chart J.
"""
from functools import lru_cache
import json
import math
from pathlib import Path
import numpy as np
from numba import njit, prange

if __package__:
    from . import adm,cartesian,exterior_io,geometry
else:
    import adm,cartesian,exterior_io,geometry

START=638
RADIUS=8.55
DX=.45
_TRI=np.triu_indices(4)
_ETA=np.diag([-1.,1.,1.,1.])[_TRI]


def axes(rec):
    x,y=(np.asarray(a,float) for a in rec['axes_xy'])
    if rec['step']<START:return x,y
    def extend(a,count):
        side=a[-1]+DX*np.arange(1,count+1)
        return np.r_[-side[::-1],a,side]
    return extend(x,7),extend(y,10)


def _section(xy):
    x,y=np.meshgrid(*xy,indexing='ij')
    u=np.abs(x)
    w=np.abs(y)-geometry.L
    out=w>0.
    A,B,*_=cartesian._face(u[out],w[out])
    r=u.copy()
    r[out]=np.hypot(A,B)
    depth=-u*np.cos(y)
    depth[out]=B
    return x,y,r,depth


def reference(xy,D):
    """Background [4,4,nx,ny], using flat padding only beyond the axis.

    The extended rectangle has unused corners that are not a collar chart.
    These corners have identically zero perturbation and lie outside every
    interpolation stencil used by rays in the tube.
    """
    x,y,_,depth=_section(xy)
    ok=depth<D
    g=np.empty((4,4,*x.shape))
    g[:]=np.diag([-1.,1.,1.,1.])[:,:,None,None]
    g[:,:,ok]=geometry.metric(x[ok],y[ok],D)[0]
    return g


@lru_cache(maxsize=2)
def _meridian(x0,y0,D):
    x,y,r,depth=_section((x0,y0))
    # Include every four-point stencil on r<=RADIUS, plus the RK stage
    # overhang. The region is monotone in |x| and |y| in the exterior.
    live=r<=RADIUS+.22
    mask=np.zeros_like(live)
    for a in range(-2,3):
        for b in range(-2,3):mask|=np.roll(live,(a,b),(0,1))
    mask[7:-7,10:-10]=False
    if np.any(depth[mask]>=D) or r[mask].min()<5.75:
        raise ValueError('exterior stencil would hit the axis or excision')
    i,j=np.nonzero(mask)
    sheet,rho,_,z,J=cartesian.forward(x[mask],y[mask],0.,D)
    # At zero azimuth J is the meridian Jacobian and rho/D. Rotate the
    # perturbation into this basis before applying J on each azimuth.
    return i,j,sheet,np.ascontiguousarray(np.column_stack(
        (rho,z,J[:,0,0],J[:,0,1],J[:,2,0],J[:,2,1],J[:,1,2])))


@lru_cache(maxsize=1)
def _layout(key,D):
    s=json.loads(key)
    n=s['n']
    h=s['h']
    if (n,h,s['cut'])!=(6,1.,4.):raise ValueError('expected v7.2 exterior layout')
    low=np.min(np.asarray(s['base'])[:,1:],axis=0)*n
    high=(np.max(np.asarray(s['base'])[:,1:],axis=0)+1)*n
    maps=[]
    valid=[]
    offset=0
    for level,name in enumerate(('base','fine')):
        scale=1<<level
        m=n*scale
        table=np.full((2,*((high-low)*scale)),-1,np.int32)
        block=np.arange(m**3,dtype=np.int32).reshape(m,m,m)
        for bank,i,j,k in s[name]:
            a,b,c=(np.array((i,j,k))*n-low)*scale
            table[bank,a:a+m,b:b+m,c:c+m]=offset+block
            offset+=m**3
        # Interior excision cells have no defined ADM representation.
        x,y,z=[(np.arange(a*scale,b*scale)+.5)/scale for a,b in zip(low,high)]
        r2=(np.hypot(x[:,None],y[None,:])-D)**2
        cutoff=s['cut'] if level else s['cut']-math.sqrt(3.)*h
        for k,zz in enumerate(z):
            sub=table[:,:,:,k]
            sub[:,r2+zz*zz<cutoff**2]=-2
        valid.append(table[table>=0])
        maps.append(table)
    ok=np.zeros(offset,bool)
    for v in valid:ok[v]=True
    return *maps,low,ok


@lru_cache(maxsize=2)
def _spec(folder):
    info=json.loads((Path(folder)/'run.json').read_bytes())['info']
    return json.dumps(info['atlas'],separators=(',',':')),exterior_io.SegmentIndex(folder)


@njit(inline='always')
def _w(t):
    a=.5*t*(1.-t)
    return -a*(1.-t),1.-t+a*(2.-3.*t),t+a*(3.*t-1.),-a*t


@njit(nogil=True,fastmath={'contract'})
def _sample(table,low,field,out,sheet,x,y,z,D,scale):
    # The closest fine correction donor is at r >= 4. Any stencil that
    # crosses Z=0 has |Z|<=2 and lies entirely to one side of rho=D
    # (sqrt(4^2-2^2)>2 sqrt(2)). Thus one disk test covers the stencil.
    inside=x*x+y*y<D*D
    u=x*scale-.5
    v=y*scale-.5
    w=z*scale-.5
    i,j,k=math.floor(u),math.floor(v),math.floor(w)
    tx,ty,tz=u-i,v-j,w-k
    ix=i-low[0]*scale
    iy=j-low[1]*scale
    iz=k-low[2]*scale
    base=sheet^int(inside and z<0.)
    mode=4
    if scale==1 and (math.hypot(x,y)-D)**2+z*z<34.:
        # Coarse prolongation at a fine donor near the excision.
        for a in range(4):
            for b in range(4):
                for c in range(4):
                    bank=base^int(inside and k+c-1<0)
                    if table[bank,ix+a-1,iy+b-1,iz+c-1]==-2:mode=2
    if mode==4:
        wx,wy,wz=_w(tx),_w(ty),_w(tz)
        off=-1
    else:
        wx=(1.-tx,tx,0.,0.)
        wy=(1.-ty,ty,0.,0.)
        wz=(1.-tz,tz,0.,0.)
        off=0
    for a in range(mode):
        for b in range(mode):
            factor=wx[a]*wy[b]
            for c in range(mode):
                bank=base^int(inside and k+c+off<0)
                index=table[bank,ix+a+off,iy+b+off,iz+c+off]
                if index<0:
                    if scale==1:raise ValueError('missing Cartesian coarse donor')
                    continue
                weight=factor*wz[c]
                for m in range(20):out[m]+=weight*field[index,m]


@njit(nogil=True,parallel=True)
def _detail(coarse,fine,low,field,D):
    for p in prange(2*fine.shape[1]):
        bank,i=p//fine.shape[1],p%fine.shape[1]
        x=(i+.5)*.5+low[0]
        work=np.empty(20,np.float64)
        for j in range(fine.shape[2]):
            y=(j+.5)*.5+low[1]
            for k in range(fine.shape[3]):
                index=fine[bank,i,j,k]
                if index<0:continue
                z=(k+.5)*.5+low[2]
                r2=(math.hypot(x,y)-D)**2+z*z
                # Only the tube r<=9.78 and its fine cubic stencil are used.
                if r2>12.**2:continue
                work.fill(0.)
                _sample(coarse,low,field,work,bank,x,y,z,D,1)
                for m in range(20):field[index,m]-=work[m]


@njit(nogil=True,parallel=True)
def _gather(coarse,fine,low,field,D,sheet,meridian,angle,out):
    for p in prange(len(sheet)):
        rho,z=meridian[p,0],meridian[p,1]
        for k in range(len(angle)):
            x,y=rho*angle[k,0],rho*angle[k,1]
            u=out[p,k]
            u.fill(0.)
            _sample(coarse,low,field,u,sheet[p],x,y,z,D,1)
            _sample(fine,low,field,u,sheet[p],x,y,z,D,2)


@njit(nogil=True,parallel=True)
def _pull(dest,index0,index1,meridian,angle,values):
    for p in prange(len(index0)):
        _,_,rx,ry,zx,zy,h=meridian[p]
        for k in range(len(angle)):
            c,s=angle[k]
            for n in (0,10):
                a,X,Y,Z,xx,xy,xz,yy,yz,zz=values[p,k,n:n+10]
                R=c*X+s*Y
                rr=c*c*xx+2*c*s*xy+s*s*yy
                rp=c*s*(yy-xx)+(c*c-s*s)*xy
                pp=s*s*xx-2*c*s*xy+c*c*yy
                rz=c*xz+s*yz
                pz=c*yz-s*xz
                v=dest[index0[p],index1[p],k]
                v[n]=a
                v[n+1]=rx*R+zx*Z
                v[n+2]=ry*R+zy*Z
                v[n+3]=h*(c*Y-s*X)
                v[n+4]=rx*rx*rr+2*rx*zx*rz+zx*zx*zz
                v[n+5]=rx*ry*rr+(rx*zy+ry*zx)*rz+zx*zy*zz
                v[n+6]=h*(rx*rp+zx*pz)
                v[n+7]=ry*ry*rr+2*ry*zy*rz+zy*zy*zz
                v[n+8]=h*(ry*rp+zy*pz)
                v[n+9]=h*h*pp


def augment(rec,u):
    """Return (extended axes, contiguous physical FP32 increments)."""
    xy=axes(rec)
    if rec['step']<START:return xy,u
    if u.dtype!=np.float32 or list(u.shape)!=rec['shape'] or u.shape[2:]!=(128,20):
        raise ValueError('expected an unpacked physical increment frame')
    D=float(rec['D'])
    atlas,index=_spec(rec['source'])
    coarse,fine,low,valid=_layout(atlas,D)
    nodes=index.read(rec['step'])
    if nodes.shape!=(20,len(valid)):raise ValueError('unexpected exterior size')
    native=rec['original_adm']
    if native:
        for a in range(0,len(valid),8192):
            v=nodes[:,a:a+8192]
            v[:,~valid[a:a+8192]]=0.
            v[:]=adm.encode(v,_ETA[:,None])
    field=np.ascontiguousarray(nodes.T)
    del nodes
    _detail(coarse,fine,low,field,D)
    ii,jj,sheet,meridian=_meridian(tuple(xy[0]),tuple(xy[1]),D)
    phase=2*np.pi*np.arange(128)/128
    angle=np.column_stack((np.cos(phase),np.sin(phase)))
    out=np.zeros((len(xy[0]),len(xy[1]),128,20),np.float32)
    out[7:-7,10:-10]=u
    for i in range(0,len(ii),128):
        sl=slice(i,i+128)
        points=meridian[sl]
        values=np.empty((len(points),128,20),float)
        _gather(coarse,fine,low,field,D,sheet[sl],points,angle,values)
        if native:
            raw=values.reshape(-1,20).T
            raw[:]=adm.decode(raw,_ETA[:,None])
        _pull(out,ii[sl],jj[sl],points,angle,values)
    return xy,out


def _check():
    """Manual CPU validation. Reads only two exterior frames and their metadata."""
    from types import SimpleNamespace
    from time import perf_counter
    if __package__:from . import atlas_replay
    else:import atlas_replay
    plan=json.loads((Path(__file__).parent/'logs/full_15/film/plan.json').read_bytes())
    for k in (246,82):
        rec=plan[k]
        D=rec['D']
        u=np.zeros(rec['shape'],np.float32)
        u[1,1,1]=np.arange(20)
        t=perf_counter()
        xy,field=augment(rec,u)
        print('k',k,'step',rec['step'],'tau',rec['tau'],'t',rec['tau']*rec['h_m'],
              'shape',field.shape,'elapsed_s',perf_counter()-t,flush=True)
        assert np.array_equal(field[7:-7,10:-10],u)
        x,y=xy
        _,_,r,_=_section(xy)
        i,j,_,meridian=_meridian(tuple(x),tuple(y),D)
        assert r[i,j].max()<9.78 and meridian[:,0].min()>0.
        for name,idx in [('new x',np.s_[[6,-7],:,:,:10]),('new y',np.s_[:,[9,-10],:,:10])]:
            print(name,'absmax',float(np.abs(field[idx]).max()))
        edge=r[i,j]>=RADIUS
        print('support beyond',RADIUS,'absmax',float(abs(field[i[edge],j[edge],:,:10]).max()))
        spec,index=_spec(rec['source'])
        info=dict(atlas=json.loads(spec),adm_transfer=rec['original_adm'])
        frame=atlas_replay._Frame(SimpleNamespace(info=info),rec['step'],D,index)
        # Both sheets, disk-bank crossing stencils, periodic angular wrap,
        # and off-axis points on the coarse and refined lattices.
        xm,ym=len(x)//2,len(y)//2
        samples=[(6,105,3),(-7,108,84),(-6,110,127),(xm,9,84),(xm,-10,32),
                 (xm-1,-10,50),(xm+1,9,95),(xm+4,4,83),(xm-4,-5,90),(-4,ym,56)]
        peak=np.zeros(2)
        for a,b,c in samples:
            bank,X,Y,Z,J=cartesian.forward(x[a],y[b],2*np.pi*D*c/128,D)
            v=frame.jets(int(bank),np.array((X,Y,Z)),0)[:,:,0].reshape(20)
            if frame.adm:v=adm.decode(v,_ETA)
            R=np.eye(4)
            R[1:,1:]=J
            A=np.zeros((2,4,4))
            I,K=_TRI
            A[:,I,K]=A[:,K,I]=v.reshape(2,10)
            ref=(R.T@A@R)[:,I,K]
            actual=field[a,b,c].reshape(2,10)
            peak=np.maximum(peak,np.max(abs(actual-ref),axis=1))
            np.testing.assert_array_equal(actual,ref.astype(np.float32))
        print('atlas max abs errors g,dt_g',peak,'FP32 exact samples',len(samples),flush=True)
        del frame,field,u


if __name__=='__main__':_check()
