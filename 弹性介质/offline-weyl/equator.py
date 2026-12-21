"""Read only committed 60 Hz frames. Export deformed y=0 tetrahedron cuts, not a projection."""
from pathlib import Path
import os,sys,io,json,time,mmap,gzip,base64,datetime,argparse
import h5py
import numpy as np

HERE=Path(__file__).resolve().parent
TARGET=HERE/'赤道截面.html'
KEYS=('soft','gel','steel')
def load(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def jsonstr(o):
    return json.dumps(o,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def progress(p):
    for _ in range(4):
        try:return load(p/'progress.json')
        except (ValueError,PermissionError):time.sleep(.08)
    raise OSError('Cannot read progress.json')

class FrozenRange(io.RawIOBase):
    """Read without taking a writer lock. Release each read-only view immediately.
    Only access the fixed prefix of the file and only frames published after H5Fflush."""
    def __init__(self,path):
        self.f=open(path,'rb',buffering=0)
        self.end=os.fstat(self.f.fileno()).st_size
        self.pos=0
    def readinto(self,buf):
        n=min(len(buf),self.end-self.pos)
        if n<=0:return 0
        lead=self.pos%mmap.ALLOCATIONGRANULARITY
        with mmap.mmap(self.f.fileno(),lead+n,access=mmap.ACCESS_READ,offset=self.pos-lead) as view:
            buf[:n]=view[lead:lead+n]
        self.pos+=n
        return n
    def seek(self,offset,whence=0):
        self.pos=offset+(0,self.pos,self.end)[whence]
        return self.pos
    def tell(self):return self.pos
    def seekable(self):return True
    def readable(self):return True
    def close(self):
        self.f.close()
        super().close()

def cut(q,cells,ref,diag,mirror,side):
    # Traces on the plane are taken from y=0+. For a tetrahedron touching the
    # plane in a face this selects the cell above it exactly once.
    y=q[:,1].copy()
    y[np.abs(y)<1.e-12]=0.
    code=np.zeros(len(cells),'u1')
    zeros=np.zeros_like(code)
    sign=(y>0).astype('u1')
    zero=(y==0).astype('u1')
    for k in range(4):
        code|=sign[cells[:,k]]<<k
        zeros+=zero[cells[:,k]]
    pos=np.array([x.bit_count() for x in range(16)],'u1')[code]
    selected=np.flatnonzero((pos>0)&((pos+zeros<4)|(zeros==3)))
    codes=code[selected]
    ids=[];edges=[]
    for typ in np.unique(codes):
        ix=selected[codes==typ]
        t=cells[ix].astype('i8')
        a=[i for i in range(4) if typ&(1<<i)]
        b=[i for i in range(4) if i not in a]
        if len(a)==2:
            pairs=[(a[0],b[0]),(a[1],b[0]),(a[1],b[1]),(a[0],b[1])]
        else:pairs=[(i,j) for i in a for j in b]
        keys=np.array([np.where(y[t[:,j]]==0,t[:,j],(t[:,i]+1)*len(q)+t[:,j])
                       for i,j in pairs]).T
        for tri in (([0,1,2],[0,2,3]) if len(a)==2 else ([0,1,2],)):
            u=keys[:,tri]
            valid=(u[:,0]!=u[:,1])&(u[:,1]!=u[:,2])&(u[:,2]!=u[:,0])
            edges.append(u[valid])
            ids.append(ix[valid])
    if not ids:return np.empty((0,3)),np.empty((0,3),'i4'),np.empty((0,5))
    edges=np.vstack(edges)
    ids=np.concatenate(ids)
    keys,tri=np.unique(edges.ravel(),return_inverse=True)
    tri=tri.reshape(-1,3)
    i,j=keys//len(q)-1,keys%len(q)
    v=q[j][:,[2,0,3]].copy()
    cross=i>=0
    pos=i[cross];neg=j[cross]
    if len(pos):
        w=-y[neg]/(y[pos]-y[neg])
        v[cross]+=w[:,None]*(q[pos][:,[2,0,3]]-v[cross])
    ax=v[tri[:,1],:2]-v[tri[:,0],:2]
    bx=v[tri[:,2],:2]-v[tri[:,0],:2]
    valid=(ax[:,0]*bx[:,1]!=ax[:,1]*bx[:,0])
    tri=tri[valid];ids=ids[valid]
    rest=ref[cells[ids]].mean(axis=1)
    # 12x12 material paint stays attached to the original cube.
    u=np.floor((rest[:,0]/side+.5)*12)
    z=np.floor((rest[:,2]/side+.5)*12)
    fields=np.column_stack((diag[ids,1],diag[ids,2],diag[ids,0],diag[ids,4],12*u+z))
    if mirror:
        vt=v.copy();vt[:,1]*=-1
        tri=np.vstack((tri,tri[:,::-1]+len(v)))
        v=np.vstack((v,vt))
        ft=fields.copy()
        ft[:,4]=12*(11-u)+z
        fields=np.vstack((fields,ft))
    return v,tri,fields

def encode(q,d,g,cells,ref,cfg,index):
    mirror=cfg['symmetry']=='D4 xy'
    if not (np.isfinite(q).all() and np.isfinite(g).all() and .5<=g[0]<=1. and g[5]>=0.):
        raise ValueError('Invalid nodal data')
    v,tr,m=cut(q,cells,ref,d,mirror,cfg['side'])
    if not np.isfinite(m).all():raise ValueError('Invalid section fields')
    live=m[:,1]<1.
    if index==0:
        a,b,c=v[tr[:,0],:2],v[tr[:,1],:2],v[tr[:,2],:2]
        area=np.abs((b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0]).sum()/2
        assert abs(area-cfg['side']**2)<1.e-10 and len(tr)==2*cfg['n']**2,(len(tr),area)
    assert len(v)<2**32
    # A scalar stream per field, with no color or time interpolation in the file.
    raw=b''.join((v.T.astype('<f4').tobytes(),tr.T.astype('<u2' if len(v)<65536 else '<u4').tobytes(),
                  m[:,:4].T.astype('<f4').tobytes(),m[:,4].astype('u1').tobytes()))
    blob=gzip.compress(raw,compresslevel=2,mtime=0)
    def mx(x):return float(x.max(initial=0))
    stress=mx(m[live,0])
    return dict(t=float(g[5]),ta=float(g[1]),ls=float(g[0]),exit=float(g[3]),nv=len(v),nt=len(tr),
                peak=stress,damage=mx(m[:,1]),plastic=mx(m[:,3]),jdev=mx(abs(m[live,2]-1.)),
                outside=bool(len(v) and v[:,0].min()>=cfg['half_depth']),
                i=index),blob

def section(folder,cache,limit=None):
    cfg=load(folder/'config.json')
    prog=progress(folder)
    assert cfg['schema']=='weyl-face-fem-1'
    cache.mkdir(exist_ok=True,parents=True)
    rows=[]
    with FrozenRange(folder/'simulation.h5') as file,h5py.File(file,'r') as h:
        tr=h['trajectory']
        end=min(int(h.attrs['frame']),int(prog['frame']),*(len(tr[k])-1 for k in ('t','q','fields','g')))
        if limit is not None:end=min(end,limit)
        ref=h['reference'][:];cells=h['tetrahedra'][:]
        assert cfg['stored_nodes']==len(ref) and cfg['stored_tets']==len(cells)
        for i in range(end+1):
            path=cache/f'{i:04}.cut'
            if not path.exists():
                g=tr['g'][i]
                if abs(g[5]-i/cfg['fps'])>1.e-8 or abs(tr['t'][i]-g[5])>1.e-8:
                    raise ValueError(f'{folder}: invalid clock at {i}')
                row,blob=encode(tr['q'][i],tr['fields'][i],g,cells,ref,cfg,i)
                tmp=path.with_suffix('.tmp')
                tmp.write_bytes(jsonstr(row).encode()+b'\n'+blob)
                tmp.replace(path)
            with path.open('rb') as f:row=json.loads(f.readline())
            rows.append((row,path))
    # Optional newer sub-frame: use only the last committed checkpoint, never an estimate.
    if limit is None and rows and prog['phase']!='complete':
        with (folder/'checkpoint.h5').open('rb') as f:checkpoint=f.read()
        with h5py.File(io.BytesIO(checkpoint),'r') as h:
            g=h['g'][:]
            if g[5]>rows[-1][0]['t']+1.e-8 and int(h.attrs['frame'])==end:
                row,blob=encode(h['q'][:],h['diag'][:],g,cells,ref,cfg,None)
                rows.append((row,blob))
    meta=dict(name=cfg['material'],phase=prog['phase'],reason=prog.get('reason',''),
              radius=cfg['initial_radius'],half=cfg['half_depth'],fps=cfg['fps'],front=cfg['front_time_A'],
              limit=cfg['end_time'],side=cfg['side'],frames=[r for r,_ in rows])
    print(folder.name, len(rows),'sections',round(rows[-1][0]['t'],6),'seconds',prog['phase'],flush=True)
    return meta,[p for r,p in rows]

def export(root,target,limit=None):
    packed={};meta={}
    for name in KEYS:
        for attempt in range(3):
            try:
                meta[name],packed[name]=section(root/name,root/'equator-cache-v1'/name,limit)
                break
            except (OSError,ValueError,KeyError,RuntimeError):
                if attempt==2:raise
                time.sleep(.3)
    data=dict(cases=meta,stamp=datetime.datetime.now().strftime('%m-%d %H:%M'),source=root.name)
    head,tail=(HERE/'equator.template.html').read_text(encoding='utf8').split('__FRAMES__')
    tmp=target.with_suffix('.partial.html')
    with tmp.open('wb') as out:
        out.write(head.replace('__SUMMARY__',jsonstr(data).replace('<',r'\u003c')).encode())
        for key in KEYS:
            for i,p in enumerate(packed[key]):
                b=p if isinstance(p,bytes) else p.read_bytes().split(b'\n',1)[1]
                out.write(f'<script type="application/octet-stream" id="{key}-{i}">'.encode())
                out.write(base64.b64encode(b))
                out.write(b'</script>\n')
        out.write(tail.encode())
    tmp.replace(target)
    print(target,round(target.stat().st_size/1048576,1),'MiB',flush=True)
if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--root',type=Path,default=Path((HERE/'latest.txt').read_text(encoding='utf-8-sig').strip()))
    args.add_argument('--output',type=Path,default=TARGET)
    args.add_argument('--limit',type=int)
    args.add_argument('--open',action='store_true')
    x=args.parse_args()
    export(x.root,x.output,x.limit)
    if x.open:os.startfile(x.output)
