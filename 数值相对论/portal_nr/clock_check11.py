"""Read-only full_11 clock diagnostic. CPU material and gravity kernels, no GPU launch."""
from pathlib import Path
import numpy as np, json, sys, ctypes as ct, time
import probe_clock_cpu as p
p.root=Path('E:/portal_nr/full_11')
p.src=p.here/'logs/full_11/source'
p.work=work=p.here/'logs/clock11'
sys.path.insert(0,str(p.here.parent/'tests'))
sys.path.insert(0,str(p.src))
def build():
    q=p.make_mesh(p.readinfo(1513),56)
    code=p.source(q,p.gravity.background(q.x,q.y,q.D,True,contravariant=True))
    code=code.replace('1./0.;','INFINITY;')
    code=code.replace('void material_site(','void material_site(int thread,').replace('void retarget(','void retarget(int thread,')
    for b in ('false','true'):
        code=code.replace('material_site<'+b+'>(U,','material_site<'+b+'>(thread,U,')
    code=code.replace('EXPORT void step(',r"""
static bool local=false;
static int X=34,Y=0,W=84,I=63,J=30;
EXPORT void limit(int x,int y,int w,int i,int j){local=true;X=x;Y=y;W=w;I=i;J=j;}
inline bool particle(int i,int r){
  return !local || (abs(i%Z-W)<=r && abs(i/Z%MY-Y)<=r+2 && abs(i/Z/MY%MX-X)<=r+4);
}
inline bool grav(int i,int r){
  return !local || (abs(i%Z-W)<=r && abs(i/Z%NY-J)<=r+7 && abs(i/Z/NY-I)<=r+9);
}
EXPORT void transport(double *U,double *M,double *buf,int *heads,double *coef,int *fail,
 double D,double *ref,double *A){
  #pragma omp parallel for schedule(static)
  for(int i=0;i<PN;i++)if(particle(i,10))retarget(i,U,M,buf,heads,coef,fail,D,ref,A);
}
EXPORT void step(""")
    for f,mask in [('solids','particle(i,11)'),('forces','particle(i,10)'),('deposit','grav(i,10)'),('gravity','grav(i,9)')]:
        code=code.replace('i++)'+f+'(i,','i++)if('+mask+')'+f+'(i,')
    (work/'mirror56.cpp').write_text(code,encoding='utf8')
def arrays(j,crop):
    cache=work/f'inner{j}.npz'
    if cache.exists():
        with np.load(cache) as z:return z['u'],z['m']
    with np.load(p.checkpoint(j)) as z:
        return np.ascontiguousarray(z['metric'][:,crop:-crop,crop:-crop]),z['material']
p.arrays=arrays
def report(c,kind,region=Ellipsis):
    h=c.h
    b=c.buf
    s,a=b[42][region],b[56][region]
    x,y,z=(u[region] for u in c.A[3:])
    acc=x*b[57][region]+y*b[58][region]+z*b[59][region]
    dm=b[55][region];da=-2*acc/h
    v2=1.-s/a
    P=h*(abs(dm)+abs(da))/s
    Q=(b[60][region]*x*x+b[63][region]*y*y+b[65][region]*z*z+2*(b[61][region]*x*y+b[62][region]*x*z+b[64][region]*y*z))/s
    rate=P+np.sqrt(P*P+2*Q)
    def pick(f):
        k=np.unravel_index(np.argmax(f),s.shape)
        loc=k if region is Ellipsis else tuple(i+(r.start or 0) for i,r in zip(k,region))
        u=loc
        return dict(id=list(map(int,u)),s=s[k],a=a[k],v=np.sqrt(v2[k]),gamma=np.sqrt(a[k]/s[k]),cap=h*c.q.h/rate[k],
             metric=dm[k],acc=da[k],net=dm[k]+da[k],linear=P[k],quad=Q[k],
             jac=b[41][loc],pos=c.M[(slice(0,3),*u)].tolist(),vel=c.M[(slice(3,6),*u)].tolist())
    rec=c.rec[c.j]
    info=dict(j=c.j,t=c.q.h*rec['tau'],kind=kind,clock=pick(rate),fast=pick(v2),slow=pick(-s),
             ref_min=rec['clock_min'],ref_cap=c.q.h*rec['step_dt']/rec['clock_rate_step'])
    a=info['clock']
    print(c.j,kind,a['id'],'cap=%.8g ref=%.8g s=%.7g v=%.7g metric=%+.4f acc=%+.4f net=%+.4f'%(a['cap'],info['ref_cap'],a['s'],a['v'],a['metric'],a['acc'],a['net']),flush=True)
    return info
def initial(j):
    if j!=1513:
        assert p.readinfo(1513)['axes_xy']==p.readinfo(j)['axes_xy']
    c=p.CPU(j,56,5)
    r=report(c,'full')
    (work/f'full{j}.json').write_text(json.dumps(r,indent=2))
    print('fast',r['fast'],'slow',r['slow'])
    return c
def replay(end=1535):
    # At 1536 the archive switches to the post-ALE state. Evaluate that
    # epoch separately, directly from the next synchronized checkpoint.
    assert 1513<=end<1536
    import adaptive_io
    c=initial(1513)
    lib=c.lib
    lib.limit.argtypes=[ct.c_int]*5
    lib.limit.restype=None
    lib.transport.argtypes=[ct.c_void_p]*6+[ct.c_double]+[ct.c_void_p]*2
    lib.transport.restype=None
    lib.limit(34,0,84,64,39)
    zone=np.s_[:,27:42,0:6,80:89]
    mat=np.s_[:,20:49,0:13,74:95]
    ga=np.s_[44:86,22:57,75:94]
    def restrict(v,r):
        w=v[(slice(None),*r)].copy()
        v.fill(0.)
        v[(slice(None),*r)]=w
    restrict(c.A,mat)
    restrict(c.G,ga)
    with (work/'track.jsonl').open('w') as f,adaptive_io.ArchiveReader(p.root,capacity=1) as ar:
        def save(kind):
            o=report(c,kind,zone)
            print(json.dumps(o),file=f,flush=True)
        save('start')
        for j in range(1514,end+1):
            c.advance()
            if c.rec[j].get('projection',{}).get('status')=='applied':
                save('pre')
                g=ar._select(j-1)
                g._select(j-1)
                assert tuple(g._window.side)==(12,12,16)
                assert np.array_equal(np.asarray(g.info['axes_xy'][0])[56:-56],c.q.x)
                for i in range(96,144,12):
                    for l in range(72,120,12):
                        for k in (64,80):
                            t=g._get((i,l,k))[j-g._base]
                            c.U[:,i-56:i-44,l-56:l-44,k:k+16]=t
                lib.transport(*(v.ctypes.data for v in [c.U,c.M,c.buf,c.heads,c.coef,c.flag]),c.q.D,c.ref.ctypes.data,c.A.ctypes.data)
                assert not c.flag[0] and c.A[3][mat].max()<1e-9
                c.M[(slice(3,6),*mat)]=c.A[(slice(0,3),*mat)]
                c.stage(0)
            save('after')
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    elif sys.argv[1]=='replay':replay()
    else:initial(int(sys.argv[1]))
