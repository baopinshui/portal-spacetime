"""CPU-only camera clearance on the full_15 branch, including both sides of joins.

Use only the ALE labels and stored displacements. h*x is the signed collar
coordinate, not proper distance in the evolving spatial metric. Global
support bounds apply to the nodes and their trilinear cells at the sampled
knots. Local bounds and ray intersections use the four moving free faces.
"""
from pathlib import Path
import ctypes
import json
import math
import os
import struct
from zipfile import ZipFile

import numpy as np

ROOT=Path('E:/portal_nr')
LOG=Path(__file__).resolve().parent/'logs/full_15/film'
CHAIN=[(5,0,374),(6,374,1206),(7,1206,1234),(8,1234,1321),
       (9,1321,1385),(11,1385,1417),(14,1417,1513),(15,1513,2113)]
EYE0=(1.21397861,2.05495986,.24524470)
EYE2=(.76479672,1.98458582,.09095106)
R,H=2.,.6/math.pi
D=R/H
PERIOD=2*math.pi*D


def camera(p):
    x,y,z=map(float,p)
    u=math.hypot(x,y)-R
    return dict(point=[x,y,z],hx=math.hypot(u,z),y=math.atan2(z,u),z=D*math.atan2(y,x))


def cameras():
    result=dict(eye0=camera(EYE0))
    x,y,z=EYE2
    rho=math.hypot(x,y)
    for d in (.38,.40,.41,.42):
        r=R+math.sqrt(d*d-z*z)
        result[f'fixedZ_{d:.2f}']=camera((x*r/rho,y*r/rho,z))
        s=d/math.hypot(rho-R,z)
        r=R+s*(rho-R)
        result[f'fixedAngle_{d:.2f}']=camera((x*r/rho,y*r/rho,z*s))
    return result


def material(p):
    # The checkpoint is ZIP_STORED. Reading the small JSON header does not
    # unpack metric.npy. Map only the first three material channels.
    with ZipFile(p) as z:
        member=z.getinfo('material.npy')
        if member.compress_type:raise ValueError('expected uncompressed restart')
    with np.load(p,allow_pickle=False) as z:
        meta=json.loads(z['__portal_checkpoint__'].tobytes())
    info=meta['info']
    if abs(info['D']-D)>1.e-12 or abs(info['h_m']-H)>1.e-12:raise ValueError('geometry')
    with p.open('rb') as f:
        f.seek(member.header_offset+26)
        a,b=struct.unpack('<HH',f.read(4))
        f.seek(a+b,1)
        if np.lib.format.read_magic(f)!=(1,0):raise ValueError('material header')
        shape,order,dtype=np.lib.format.read_array_header_1_0(f)
        if order or dtype!=np.float64 or shape!=(6,2,*info['material_shape']):
            raise ValueError('material shape')
        # Stream the contiguous 25 MiB displacement slab once. Gathering
        # strided face vertices on the disk mapping directly creates many
        # seeks on the drive shared with the live solver.
        m=np.memmap(p,dtype,'r',offset=f.tell(),shape=(3,*shape[1:])).copy()
    axes=info.get('ale_axes')
    labels=[np.asarray(a) for a in axes] if axes else [
        (np.arange(n)-.5*(n-1))*(math.pi/(n-1)) for n in shape[2:4]]
    for a,n in zip(labels,shape[2:4]):
        if len(a)!=n or not np.all(np.diff(a)>0.) or not np.allclose(a[[0,-1]],[-math.pi/2,math.pi/2]):
            raise ValueError('wrong material labels')
    return meta,m,labels


def face(m,labels,phase,axis,side):
    # A uniformly advancing azimuthal label wraps once at the last cell.
    u=(m[:,phase,side,:,:] if axis==0 else m[:,phase,:,side,:]).copy()
    u[axis]+=labels[axis][side]
    u[1-axis]+=labels[1-axis][:,None]
    u[2]+=PERIOD/m.shape[-1]*np.arange(m.shape[-1])
    u[0]*=H
    if not np.isfinite(u).all():raise ValueError('nonfinite free face')
    end=u[...,:1].copy()
    end[2]+=PERIOD
    a=np.concatenate((u,end),axis=-1)
    return np.stack((a[:,:-1,:-1],a[:,1:,:-1],a[:,1:,1:],a[:,:-1,1:]),axis=0).reshape(4,3,-1)


def ray(q,y,z):
    """Largest h*x on triangles intersecting the line of fixed y,z."""
    hits=[]
    for i in (1,2):
        a=q[0]
        b=q[i]-a
        c=q[i+1]-a
        v,w=y-a[1],z-a[2]
        det=b[1]*c[2]-b[2]*c[1]
        use=det!=0
        s=(v*c[2]-w*c[1])[use]/det[use]
        t=(w*b[1]-v*b[2])[use]/det[use]
        ok=(s>=-1.e-10)&(t>=-1.e-10)&(s+t<=1.+1.e-10)
        hits.extend((a[0,use]+s*b[0,use]+t*c[0,use])[ok])
    return hits


def check(run,p,views):
    meta,m,labels=material(p)
    step,info=meta['step'],meta['info']
    tau=info['times'][step-info['clock']['step']]
    hx=(m[0]+labels[0][None,:,None,None])*H
    if not np.isfinite(hx).all():raise ValueError('nonfinite material x')
    result=dict(run=run,step=step,t=H*tau,ale='ale_axes' in info,phase=info.get('restart_phase'),
                hx_max=float(hx.max()),hx_min=float(hx.min()),
                max_index=list(map(int,np.unravel_index(hx.argmax(),hx.shape))),faces={},views={})
    # A bilinear patch lies inside its four corners' coordinate bounds.
    # Ray-plane hits below are a separate piecewise-planar estimate.
    envelopes={k:[] for k in views}
    hits={k:[] for k in views}
    for phase in range(2):
        for axis in range(2):
            for side in (0,-1):
                name=f"{phase}{'-' if side==0 else '+'}{'xy'[axis]}"
                q=face(m,labels,phase,axis,side)
                lo,hi=q.min(axis=0),q.max(axis=0)
                if np.any(hi[2]-lo[2]>=PERIOD/2):raise ValueError('invalid ring unwrap')
                result['faces'][name]=dict(hx_max=float(hi[0].max()),hx_min=float(lo[0].min()),
                                           y_min=float(lo[1].min()),y_max=float(hi[1].max()))
                for k,camera0 in views.items():
                    y,z=camera0['y'],camera0['z']
                    z=z+PERIOD*np.rint((.5*(hi[2]+lo[2])-z)/PERIOD)
                    use=(lo[1]<=y)&(y<=hi[1])&(lo[2]<=z)&(z<=hi[2])
                    if not use.any():continue
                    envelopes[k].append((float(hi[0,use].max()),name))
                    hits[k].extend((float(h),name) for h in ray(q[:,:,use],y,z[use]))
    for name,eye in views.items():
        bound,surface=max(envelopes[name])
        x,hit=max(hits[name])
        if x>bound+1.e-12:raise ArithmeticError('face envelope')
        result['views'][name]=dict(global_gap=eye['hx']-result['hx_max'],
             local_gap=eye['hx']-bound,local_face=surface,ray_gap=eye['hx']-x,ray_face=hit)
    return result


def run():
    if os.name=='nt':
        # Background mode lowers I/O scheduling priority while the solver writes.
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x00100000)
    LOG.mkdir(exist_ok=True,parents=True)
    views=cameras()
    rows=[]
    for number,first,last in CHAIN:
        root=ROOT/f'full_{number:02d}'
        for p in sorted(root.glob('checkpoint_*.npz')):
            if not first<=int(p.stem.split('_')[-1])<=last:continue
            row=check(number,p,views)
            rows.append(row)
            print(number,row['step'],row['phase'],round(row['hx_max'],6),
                  *(round(row['views'][k]['local_gap'],6) for k in ('eye0','fixedZ_0.40','fixedZ_0.42')),flush=True)
        if rows[-1]['step']!=last:raise ValueError('incomplete branch')
    for (_,_,j),(r,_,_) in zip(CHAIN,CHAIN[1:]):
        pair=[row for row in rows if row['step']==j]
        if len(pair)!=2 or pair[1]['run']!=r or pair[0]['t']!=pair[1]['t']:
            raise ValueError('incomplete join')
    worst={}
    for name in views:
        worst[name]={}
        for item in ('global_gap','local_gap','ray_gap'):
            a=min(rows,key=lambda row:row['views'][name][item])
            worst[name][item]=dict(value=a['views'][name][item],run=a['run'],step=a['step'])
        print(name,worst[name])
    output=dict(views=views,counts=len(rows),worst=worst,rows=rows)
    (LOG/'camera_clearance.json').write_text(json.dumps(output,allow_nan=False,indent=1),encoding='utf8')


if __name__=='__main__':run()
