"""Pack meridional physical fields in a self-contained browser viewer."""
import base64, gzip, json, os, time, sys
from pathlib import Path
import numpy as np
from v6_slice_build import cut_3d, fields, groups, fmt
import geometry, cartesian
HERE=Path(__file__).resolve().parent
CACHE=Path(os.environ['TEMP'])/'portal-v6-meridian-1279'
DEST=HERE/'v6_门心纵剖面.html'
steps=sorted({int(p.stem.split('_')[-1]) for run in ['full_05','full_06']
           for p in Path('E:/portal_nr',run).glob('checkpoint_*.npz')})
angle=84*np.pi/64
L=np.pi/2
slot=np.zeros((4,4),int)
a,b=np.triu_indices(4)
slot[a,b]=slot[b,a]=np.arange(10)
for i,(name,text) in enumerate(zip(('00','0u','0v','0w','uu','uv','uw','vv','vw','ww'),
             ('时间','时间与直径','时间与门轴','时间与面外','直径方向','直径与门轴','直径与面外','门轴方向','门轴与面外','面外方向'))):
    fields[6+i]=('δg'+name,text,1)
fields[0]=('g₀₀','时间分量',0)

def quantities(row,base,P):
    # P maps the common reference triad to chart spatial components.
    metric=row[:10].T[:,slot]+base
    G=metric[:,1:,1:]
    inv=np.linalg.inv(metric)
    si=np.linalg.inv(G)
    lapse=1/np.sqrt(-inv[:,0,0])
    shift=np.sqrt(np.einsum('nij,ni,nj->n',si,metric[:,0,1:],metric[:,0,1:]))
    vol=np.sqrt(np.linalg.det(G)/np.linalg.det(base[:,1:,1:]))-1
    normal=-lapse[:,None]*inv[:,0,:]
    stress=row[20:30].T[:,slot]
    flux=(stress@normal[:,:,None])[:,:,0]
    density=np.sum(flux*normal,axis=1)
    j=np.sqrt(np.einsum('nij,ni,nj->n',si,flux[:,1:],flux[:,1:]))
    press=np.einsum('nij,nij->n',si,stress[:,1:,1:])/3
    M=metric-base
    P4=np.zeros_like(metric);P4[:,0,0]=1;P4[:,1:,1:]=P
    dm=(P4.transpose(0,2,1)@M@P4)[:,a,b].T
    dm[0]=row[0]
    def norm(q):return np.linalg.norm(np.einsum('nij,in->jn',P4,q),axis=0)
    vals=np.vstack([row[0]-1,lapse,shift,row[38],vol,row[10],dm,density,j,press,row[20],
                    np.zeros((8,len(lapse))),norm(row[34:38]),norm(row[30:34])])
    assert len(vals)==len(fields) and np.isfinite(vals).all()
    return vals

def basis(x,y,sigma,side,D):
    # On the half-annulus use the orthonormal (s,theta) frame rotated into
    # the reference diameter and axial directions. On the disk use the chart Jacobian.
    P=np.zeros((len(x),3,3))
    c=np.cos(y);s=np.sin(y)
    b=np.where(abs(x)<=L,L-np.cos(x),abs(x))
    P[:,0,0]=side*sigma*c;P[:,0,1]=sigma*s
    P[:,1,0]=-side*s/b;P[:,1,1]=c/b
    P[:,2,2]=side/(1+b*c/D)
    f=abs(y)>L
    rho,Z,rx,ry,zx,zy,det=cartesian._meridian(x[f],y[f],np.full(f.sum(),D))
    P[f,0,0]=side*zy/det;P[f,1,0]=-side*zx/det
    P[f,0,1]=-sigma*ry/det;P[f,1,1]=sigma*rx/det
    P[f,2,2]=side*D/rho
    return P

def pack(path):
    dest=path.with_suffix('.mer')
    if dest.exists() and dest.stat().st_mtime>max(path.stat().st_mtime,Path(__file__).stat().st_mtime):return dest
    with np.load(path) as f:
        D=float(f['D']);x=f['x'];y=f['y']
        atlas=bool(f['has_atlas'])
        # Keep all original knots through the Cartesian transition at 4h.
        ix=np.flatnonzero(abs(x)<5.1)
        iy=np.flatnonzero(abs(y)<6.6)
        x=x[ix];y=y[iy]
        assert x[len(x)//2]==y[len(y)//2]==0
        data=dict(step=int(f['step']),tau=float(f['tau']),t=float(f['tau']*f['h']),
                  x=x[len(x)//2:].tolist(),y=y.tolist(),atlas=atlas,fields=[])
        gx,gy=np.meshgrid(x,y,indexing='ij')
        base=geometry.metric(gx,gy,D)[0].transpose(2,3,0,1)
        msk=np.ones_like(gx,bool)
        polar=abs(gy)<=L
        dr=abs(gx).copy()
        u,v,*_=cartesian._face(gx[~polar],abs(gy[~polar])-L)
        dr[~polar]=np.hypot(u,v)
        if atlas:msk=dr<4.75
        parts=[]
        for k,side in [(20,-1),(84,1)]:
            row=f[f'cut{k}'][:,ix][:,:,iy]
            # Axis of the deformed material cut is exactly phi_k, including azimuthal motion.
            mat=f[f'mat{k}']
            material=[]
            for ph in (0,1):
                pos=np.ascontiguousarray(mat[:3,ph].transpose(1,2,3,0))
                val=mat[3:,ph].copy()
                val[2]=np.sqrt(val[2])
                material.extend(cut_3d(pos,np.ascontiguousarray(val.transpose(1,2,3,0)),x,y,0.).transpose(0,2,1))
            for sigma in [-1,1]:
                ii=(gx*sigma>=0)&msk
                P=basis(gx[ii],gy[ii],sigma,side,D)
                ref=base[ii]
                assert np.max(abs(P.transpose(0,2,1)@ref[:,1:,1:]@P-np.eye(3)))<5e-11
                full=np.full((len(fields),len(x),len(y)),np.nan)
                full[:,ii]=quantities(row[:,ii],ref,P)
                full[20:28]=material
                select=np.arange(len(x)//2,len(x)//2+sigma*(len(x)//2+1),sigma)
                parts.append(full[:,select].copy())
        inner=np.stack(parts,axis=1)
        outer=None
        coord=f['cart_u'];axis=f['cart_v']
        data.update(u0=coord[0],v0=axis[0],du=float(coord[1]-coord[0]),nx=len(coord),ny=len(axis))
        if atlas:
            raw=f['exterior'].astype(float)
            # At the interior disk the two v=0 limits are independent.
            # Negative-v samples on opposite sheets at +/-0.2 are within
            # the same cell-centred interpolation interval (min half-step .25).
            # Their mean is the negative bank's exact linear trace in the
            # original Cartesian components, before flipping the local v basis.
            j0=len(axis)//2
            assert axis[j0]==0 and np.isclose(axis[j0-1],-.2)
            lower=raw[:,:,j0].copy()
            inside=abs(coord)<D
            lower[:,:,inside]=raw[:,:,j0-1].mean(axis=1)[:,None,inside]
            raw=np.concatenate((raw[:,:,:j0],lower[:,:,None,:],raw[:,:,j0:]),axis=2)
            axis=np.insert(axis,j0,0.)
            data['ny']=len(axis)
            rr=np.hypot(abs(coord[None,:])-D,axis[:,None])
            use=rr>=3.65
            outer=np.full((len(fields),2,*use.shape),np.nan)
            for sidx,sigma in enumerate([-1,1]):
                P=np.broadcast_to(np.array([[np.cos(angle),0,-np.sin(angle)],[np.sin(angle),0,np.cos(angle)],[0,sigma,0]]),(use.sum(),3,3))
                ref=np.broadcast_to(np.diag([-1.,1.,1.,1.]),(use.sum(),4,4))
                outer[:,sidx][:,use]=quantities(raw[:,1-sidx][:,use],ref,P)
            outer[20:28]=np.nan
        for j in range(len(fields)):
            arrays=[inner[j]]
            if atlas and not 20<=j<28:arrays.append(outer[j])
            blocks=[];factors=[]
            # Preserve perturbations on top of a nonzero static background.
            offset={0:-1.,1:1.,21:1.,22:1.,25:1.,26:1.}.get(j,0.)
            low,high=np.inf,-np.inf
            for field in arrays:
                low=min(low,float(np.nanmin(field)));high=max(high,float(np.nanmax(field)))
                vals=field-offset
                scale=np.nanmax(abs(vals))
                scaled=np.arcsinh(vals*(1e5/(scale or 1.)))*(32767/np.arcsinh(1e5))
                quant=np.where(np.isnan(vals),-32768,np.rint(scaled)).astype('<i2')
                delta=np.diff(quant,axis=-1,prepend=np.zeros_like(quant[...,:1]))
                blocks.append(delta.tobytes());factors.append(float(scale))
            blob=base64.b64encode(gzip.compress(b''.join(blocks),compresslevel=3,mtime=0)).decode('ascii')
            data['fields'].append([low,high,offset,factors,blob])
        tmp=dest.with_suffix('.mer.part')
        tmp.write_text(fmt(data),encoding='utf8')
        tmp.replace(dest)
        print(path.name,round(dest.stat().st_size/1e6,2),'MB',round(data['fields'][6][1],6),flush=True)
    return dest

def main():
    selected=[0,374,534,1078,1279] if '--test' in sys.argv else steps
    packed={}
    for n in dict.fromkeys([0,1279,*selected]):
        p=CACHE/f'{n:04d}.npz'
        for i in range(90):
            if p.exists():break
            time.sleep(1)
        packed[n]=pack(p)
    if '--cache' in sys.argv:return
    out=CACHE/'test.html' if '--test' in sys.argv else DEST
    before,after=(HERE/'v6_meridian.html.in').read_text(encoding='utf8').split('__ROWS__')
    after=after.replace('__FIELDS__',fmt(fields)).replace('__GROUPS__',fmt(groups))
    temp=out.with_suffix('.html.part')
    with temp.open('w',encoding='utf8') as f:
        f.write(before)
        for i,n in enumerate(selected):
            if i:f.write(',\n')
            f.write(packed[n].read_text(encoding='utf8'))
        f.write(after)
    temp.replace(out)
    print(out,out.stat().st_size)
if __name__=='__main__':main()
