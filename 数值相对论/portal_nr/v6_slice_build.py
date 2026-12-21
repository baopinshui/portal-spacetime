"""Build one self-contained preview of the v6 equatorial and two companion cuts."""
from pathlib import Path
import base64, gzip, json, os, sys, time
import numpy as np
from numba import njit
HERE=Path(__file__).resolve().parent
CACHE=Path(os.environ['TEMP'])/'portal-v6-equator-1279'
sys.path.insert(0,str(HERE/'logs/full_06/source'))
import geometry
DEST=HERE/'v6_赤道切片.html'
groups=['时空几何','度规扰动','物质源','正相材料','负相材料','约束诊断']
fields=[
 ('g₀₀','时间分量',0),('α','切片间隔系数',0),('‖β‖','移位矢量长度',0),
 ('K','外曲率迹',0),('ΔV/V₀','空间体积元相对变化',0),('∂τ g₀₀','时间分量变化率',0),
 *[('δg'+sym,desc,1) for sym,desc in zip(('₀₀','₀ₓ','₀ᵧ','₀𝓏','ₓₓ','ₓᵧ','ₓ𝓏','ᵧᵧ','ᵧ𝓏','𝓏𝓏'),
 ('时间','时间与横向','时间与极角','时间与环向','横向','横向与极角','横向与环向','极角','极角与环向','环向'))],
 ('ρ','法向观者能量密度',2),('‖j‖','动量密度大小',2),('S/3','平均空间应力',2),('T₀₀','能动张量时间分量',2),
 *[(sym+sig,desc,group) for sig,group in [('⁺',3),('⁻',4)] for sym,desc in
    [('‖B−I‖','应变强度'),('J','材料映射行列式'),('dσ/dτ','材料固有时速率'),('cₘₐₓ','最大体波声速')]],
 ('‖𝓡‖','爱因斯坦约束残差',5),('‖C‖','波规范残差',5)]
def fmt(o):
    return json.dumps(o,ensure_ascii=False,separators=(',',':'),allow_nan=False)

@njit
def cut_3d(pos,data,U,V,period):
    # Each deformed hexahedron uses the six tetrahedra through its main diagonal.
    # Barycentric interpolation at the gravity grid points on w=0.
    result=np.full((data.shape[3],len(V),len(U)),np.nan)
    nx,ny,nz=pos.shape[:3]
    corners=np.zeros((8,3)); values=np.zeros((8,data.shape[3]))
    inds=np.array([[4,6],[4,5],[2,6],[2,3],[1,5],[1,3]])
    for i in range(nx-1):
      for j in range(ny-1):
       for k in range(nz if period>0 else nz-1):
        lo=1e20;hi=-1e20
        for m in range(8):
            a=i+m//4; b=j+(m//2)%2; c=(k+m%2)%nz
            w=pos[a,b,c,2]
            lo=min(lo,w);hi=max(hi,w)
        if lo>1e-12 or hi< -1e-12:continue
        for m in range(8):
            a=i+m//4; b=j+(m//2)%2; c=(k+m%2)%nz
            corners[m]=pos[a,b,c]
            if c==0 and k==nz-1:corners[m,0]+=period
            values[m]=data[a,b,c]
        for h in range(6):
            a,b=inds[h,0],inds[h,1]
            if (min(corners[0,2],corners[7,2],corners[a,2],corners[b,2])>1e-12 or
              max(corners[0,2],corners[7,2],corners[a,2],corners[b,2])< -1e-12):continue
            ul=min(corners[0,0],corners[7,0],corners[a,0],corners[b,0])-1e-12
            ur=max(corners[0,0],corners[7,0],corners[a,0],corners[b,0])+1e-12
            vl=min(corners[0,1],corners[7,1],corners[a,1],corners[b,1])-1e-12
            vr=max(corners[0,1],corners[7,1],corners[a,1],corners[b,1])+1e-12
            j0=np.searchsorted(V,vl);j1=np.searchsorted(V,vr)
            if j1<=j0:continue
            ax,ay,az=corners[a]-corners[0]
            bx,by,bz=corners[b]-corners[0]
            cx,cy,cz=corners[7]-corners[0]
            d=ax*(by*cz-bz*cy)+ay*(bz*cx-bx*cz)+az*(bx*cy-by*cx)
            if abs(d)<1e-18:raise ValueError('collapsed display tetrahedron')
            for n in range(-1 if period>0 and ul<0 else 0,2 if period>0 and ur>=period else 1):
                i0=np.searchsorted(U,ul-n*period);i1=np.searchsorted(U,ur-n*period)
                for iv in range(j0,j1):
                    for iu in range(i0,i1):
                        if np.isfinite(result[0,iv,iu]):continue
                        x=U[iu]+n*period-corners[0,0];y=V[iv]-corners[0,1];z=-corners[0,2]
                        r=(x*(by*cz-bz*cy)+y*(bz*cx-bx*cz)+z*(bx*cy-by*cx))/d
                        s=(x*(cy*az-cz*ay)+y*(cz*ax-cx*az)+z*(cx*ay-cy*ax))/d
                        t=(x*(ay*bz-az*by)+y*(az*bx-ax*bz)+z*(ax*by-ay*bx))/d
                        v=1-r-s-t
                        if min(r,s,t,v)>=-1e-9:
                            for f in range(data.shape[3]):
                                result[f,iv,iu]=v*values[0,f]+r*values[a,f]+s*values[b,f]+t*values[7,f]
    return result

def build(src,side):
    x,y,D=src['x'],src['y'],float(src['D'])
    z=np.arange(128)*(2*np.pi*D/128)
    row=src[side]
    if side=='eq': U,V=z,x;gx,gy=x[:,None],0.;dims=[2,0,1]
    if side=='mid':U,V=z,y;gx,gy=0.,y[:,None];dims=[2,1,0]
    if side=='cut':
        U,V=x,y;gx,gy=x[None,:],y[:,None];dims=[0,1,2]
        row=row.transpose(0,2,1)
    base=geometry.metric(gx,gy,D)[0].transpose(2,3,0,1)
    a,b=np.triu_indices(4)
    slot=np.zeros((4,4),int);slot[a,b]=slot[b,a]=np.arange(10)
    g=base+row[:10].transpose(1,2,0)[:,:,slot]
    T=row[20:30].transpose(1,2,0)[:,:,slot]
    inv=np.linalg.inv(g)
    alpha=1/np.sqrt(-inv[...,0,0])
    normal=-alpha[...,None]*inv[...,0,:]
    spatial=g[...,1:,1:]
    si=np.linalg.inv(spatial)
    beta2=np.einsum('...ij,...i,...j->...',si,g[...,0,1:],g[...,0,1:])
    dv=np.sqrt(np.linalg.det(spatial)/np.linalg.det(base[...,1:,1:]))-1
    flux=np.einsum('...ij,...j->...i',T,normal)
    rho=np.sum(flux*normal,axis=-1)
    momentum=np.sqrt(np.einsum('...ij,...i,...j->...',si,flux[...,1:],flux[...,1:]))
    press=np.einsum('...ij,...ij->...',si,T[...,1:,1:])/3
    out=[g[...,0,0],alpha,np.sqrt(beta2),row[38],dv,row[10],*row[:10],rho,momentum,press,T[...,0,0]]
    assert np.isfinite(out).all()
    m=src['mat_'+side]
    for ph in (0,1):
        pos=np.ascontiguousarray(m[dims,ph].transpose(1,2,3,0))
        if side=='cut':pos[...,2]-=z[84]
        values=m[9:13,ph].copy()
        values[2]=np.sqrt(values[2])
        values=np.ascontiguousarray(values.transpose(1,2,3,0))
        mv=cut_3d(pos,values,U,V,0. if side=='cut' else 2*np.pi*D)
        if int(src['step'])==0:
            mask=(abs(V[:,None])<np.pi/2+1e-10)&((abs(U[None,:])<np.pi/2+1e-10) if side=='cut' else np.ones((1,len(U)),bool))
            assert np.array_equal(mask,np.isfinite(mv[0]))
        assert np.isfinite(mv[0]).any() and np.nanmin(mv[1])>0
        assert np.isfinite(mv[:,len(V)//2,len(U)//2]).all()
        out.extend(mv)
    out.extend([np.linalg.norm(row[34:38],axis=0),np.linalg.norm(row[30:34],axis=0)])
    assert len(out)==len(fields)
    out=np.array(out)
    if side!='cut': U=np.arange(128)*360/128
    lo=np.nanmin(out,axis=(1,2));hi=np.nanmax(out,axis=(1,2))
    scale=np.maximum(abs(lo),abs(hi))
    # Signed display-only companding. -32768 denotes outside this phase.
    r=out/np.where(scale>0,scale,1)[:,None,None]
    comp=np.arcsinh(r*1000)*(32767/np.arcsinh(1000.))
    packed=np.where(np.isnan(comp),-32768,np.rint(comp)).astype('<i2')
    delta=np.diff(packed,axis=2,prepend=np.zeros_like(packed[:,:,:1]))
    assert np.array_equal(packed,np.cumsum(delta,axis=2,dtype='<i2'))
    blob=gzip.compress(delta.tobytes(),compresslevel=3,mtime=0)
    return dict(u=U.tolist(),v=V.tolist(),lo=lo.tolist(),hi=hi.tolist(),data=base64.b64encode(blob).decode('ascii'))

def cache(p):
    name=p.with_suffix('.v6json')
    if name.exists() and name.stat().st_mtime>max(Path(__file__).stat().st_mtime,p.stat().st_mtime):return name
    with np.load(p) as src:
        entry=dict(step=int(src['step']),tau=float(src['tau']),t=float(src['tau']*src['h']))
        for key in ('eq','mid','cut'):entry[key]=build(src,key)
    name.write_text(fmt(entry),encoding='utf8')
    print(entry['step'],round(entry['tau'],4),round(name.stat().st_size/1e6,2),'MB',flush=True)
    return name

def main():
    paths={int(p.stem.split('_')[-1]) for run in ['full_05','full_06']
           for p in Path('E:/portal_nr',run).glob('checkpoint_*.npz')}
    targets=sorted(paths)
    if '--test' in sys.argv:targets=[0,374,1078,1279]
    entries={}
    for n in dict.fromkeys([0,1279,*targets]):
        p=CACHE/f'{n:04d}.npz'
        for _ in range(120):
            if p.exists():break
            time.sleep(1)
        entries[n]=cache(p)
    doc=(HERE/'v6_slice_template.html').read_text(encoding='utf8')
    doc=doc.replace('__FIELDS__',fmt(fields)).replace('__GROUPS__',fmt(groups))
    before,after=doc.split('__DATA__')
    dest=CACHE/'test.html' if '--test' in sys.argv else DEST
    part=dest.with_suffix('.html.part')
    last=-1
    with part.open('w',encoding='utf8') as f:
        f.write(before)
        for i,n in enumerate(targets):
            row=entries[n].read_text(encoding='utf8')
            m=json.loads(row)
            assert m['tau']>last and m['step']==n
            last=m['tau']
            if i:f.write(',\n')
            f.write(row)
        f.write(after)
    part.replace(dest)
    print(dest,len(targets),dest.stat().st_size)
if __name__=='__main__':main()
