"""GPU equal-s replay from the resolved stationary atlas, three fixed cameras."""
import os,sys,json,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.ndimage import distance_transform_edt
from spacelike_render import cp,HERE,Image
from spacelike_film import saveframe,encode,VIEWS

def module(four):
    def read(name):return (HERE/name).read_text(encoding='utf-8-sig')
    g=read('render72_geo.cu')
    lines=[g[:g.index('struct Sym')],g[g.index('struct Map3'):g.index('DEV Ray inward')],g[g.index('DEV unsigned char quant3'):g.index('struct State3')]]
    scene=read('render72_scene.cuh').split('__device__ __noinline__ int label')[0]+read('spacelike_scene.cuh')
    src='\n'.join([scene]+lines+[read('spacelike_pair.cu')])
    return cp.RawModule(code=('#define FOUR\n' if four else '')+src,options=('--std=c++17','--extra-device-vectorization'))

def prepare(folder):
    masks=[];dist=[];src=[];nbr=[];base=0
    m=np.load(folder/'atlas.npz')
    for k in range(4):
        mask=m[f'mask{k}']>0
        if k==3:
            # Reference exterior outside the numerical box, continued analytically in w.
            mask=np.pad(mask,((1,1),(1,1),(7,7)),constant_values=True)
        masks.append(mask)
        # Depth is used only to select an overlap, never to mix metrics of two charts.
        pad=((0,0),(0,0),(8,8)) if not k else ((0,0),(0,0),(0,0))
        m0=np.pad(mask,pad,mode='wrap')
        dep=distance_transform_edt(m0 if k==3 else np.pad(m0,1))-1.
        if k!=3:dep=dep[1:-1,1:-1,1:-1]
        dep-=distance_transform_edt(~m0)
        if not k:dep=dep[:,:,8:-8]
        dist.append(dep.astype('f').ravel())
        idx=np.arange(mask.size,dtype=np.int32).reshape(mask.shape)+base
        n=[]
        for j in range(3):
            for step in (-1,1):
                valid=np.roll(mask,-step,axis=j)
                if k or j!=2:
                    sel=[slice(None)]*3;sel[j]=-1 if step>0 else 0
                    valid[tuple(sel)]=False
                n.append(np.where(valid,np.roll(idx,-step,axis=j),idx))
        nbr.append(np.stack(n,axis=-1).reshape(-1,6))
        # Only the derivative stencils of boundary cells can touch the completion layer.
        nearest=distance_transform_edt(~mask,return_distances=False,return_indices=True)
        dq=np.indices(mask.shape,dtype='i')-nearest
        src.append(np.stack((idx[tuple(nearest)],*dq),axis=-1).reshape(-1,4))
        base+=mask.size
    return masks,np.concatenate(dist),np.concatenate(nbr),np.concatenate(src)

class Twin:
    def __init__(self,root,four=False):
        self.folder=root/'spacetime'
        mod=module(four)
        self.fn=mod.get_function('twin')
        self.pack=mod.get_function('pack')
        self.slopes=mod.get_function('slopes')
        print('CUDA',self.fn.attributes,flush=True)
        self.masks,d,n,s=prepare(self.folder)
        self.folder=root/'lab'
        self.ts=np.load(self.folder/'times.npy')
        self.outer=dict(np.load(self.folder/'outer.npz'))
        self.depth,self.nbr,self.source=map(cp.asarray,(d,n,s))
        self.n=n.shape[0]
        self.mask=np.concatenate([a.ravel() for a in self.masks])
        self.mask[1056278:][self.outer['mask'].ravel()]=False
        g=np.load(root/'spacetime/lab.npz')
        self.geom={key:g[key].astype('f') for key in ('offset','den','dO','dD','z0','zs','dzs','Z')}
        self.nearest=s[:,0]
        self.ext=1056278+np.flatnonzero(self.outer['mask'].ravel())
        self.J=cp.empty((self.n,4),'f')
        self.v=cp.empty((self.n,6),'f');self.vol=cp.empty((self.n,6,4),'f')
    def load(self,k):
        u=np.load(self.folder/f'{k:04d}.npy')
        a=np.zeros((self.n,6),'f')
        a[self.mask]=u
        t=self.ts[k]
        D=self.geom
        s=(t+D['offset'])/D['den']
        ds=(D['dO']-s[:,None]*D['dD'])/D['den'][:,None]
        J=np.empty((self.n,4),'f')
        J[self.mask,:3]=D['z0']+D['zs'][:,None]*ds+s[:,None]*D['dzs']
        J[self.mask,3]=D['Z']+s*D['zs']
        J[self.ext,:3]=self.outer['z']+t*self.outer['dz']
        J[self.ext,3]=self.outer['pos']+t*self.outer['vel']
        J=J[self.nearest]
        row=1056278+33*45
        self.axial=np.float32(np.interp(0.,J[row:row+45,3],(np.arange(45)-22)*.099))
        self.J.set(J)
        x,y,z=J[604800:,:3].T
        if z.min()<=0.:raise ArithmeticError('singular axial chart')
        g=a[604800:]
        l=-x/z;m=-y/z;n=1./z
        g[:,0]+=l*(2*g[:,2]+l*g[:,5])
        g[:,1]+=l*g[:,4]+m*g[:,2]+l*m*g[:,5]
        g[:,3]+=m*(2*g[:,4]+m*g[:,5])
        g[:,2]=n*(g[:,2]+l*g[:,5])
        g[:,4]=n*(g[:,4]+m*g[:,5])
        g[:,5]*=n*n
        a[self.ext]=np.array([1,0,0,1,0,1],'f')
        return a
    def metric(self,a,b,w):
        shape=((self.n+127)//128,),(128,)
        self.pack(*shape,(a,b,np.int32(self.n),np.float32(w),self.v))
        self.slopes(*shape,(self.v,self.nbr,self.source,np.int32(self.n),self.vol))
    def render(self,view,height,step,settings=None):
        radius,zoom=settings or [(5.35,.855),(8.65,1.38),(6.5,.96)][view]
        h=height;w=h*16//9;n=w*h
        out=cp.empty((n,4),'u1');diag=cp.empty(n,'f');stats=cp.empty((n,4),'f')
        now=time.perf_counter()
        for i in range(0,n,32768):
            count=min(32768,n-i)
            self.fn(((count+127)//128,),(128,),(self.vol,self.depth,self.J,*map(np.int32,(w,h,i,count,view)),
                *map(np.float32,(step,radius,zoom,self.axial)),out[i:],diag[i:],stats[i:]))
        px=out.get().reshape(h,w,4)
        secs=time.perf_counter()-now
        code=np.bincount(px[...,3].ravel(),minlength=10)
        norm=np.percentile(diag.get(),[50,95,99,100])
        info=dict(status=code.tolist(),norm=norm.tolist(),seconds=round(secs,3),view=view,step=step,
            path=np.percentile(stats.get()[:,:3],[50,99,100],axis=0).tolist())
        return px,info

def probe(root,args):
    t=Twin(root,'four' in args)
    for k in (0,90,180):
        a=cp.asarray(t.load(k));t.metric(a,a,0.)
        for view in (0,1,2):
            for step in [.46,.23] if 'compare' in args else [.46]:
                px,info=t.render(view,360,step)
                print(k,view,step,info,flush=True)
                tag='4' if 'four' in args else '2'
                Image.fromarray(px[...,:3]).save(root/f'seam{tag}_{k}_{view}_{step}.png')
def film(root):
    inst=Twin(root,True)
    folders=[root/f'pair_{s}' for s in VIEWS]
    for folder in folders:folder.mkdir(exist_ok=True)
    gamma=2./np.sqrt(3.)
    with ThreadPoolExecutor(2) as writer:
        pending=[]
        for i,t in enumerate(inst.ts):
            if all((d/f'{i:04d}.json').exists() for d in folders):continue
            g=cp.asarray(inst.load(i))
            inst.metric(g,g,0.)
            for v,d in enumerate(folders):
                if (d/f'{i:04d}.json').exists():continue
                pic,info=inst.render(v,1080,.292)
                info.update(frame=i,T_m=3.7800295474387524+gamma*t,lab_delta_m=gamma*(t+.2595))
                print('frame',i,v,time.strftime('%H:%M:%S'),info['seconds'],info['status'],np.round(info['norm'][2:],5),flush=True)
                if len(pending)>2:pending.pop(0).result()
                pending.append(writer.submit(saveframe,d/f'{i:04d}.png',pic,info))
        for job in pending:job.result()
    for d in folders:encode(d,d.name+'.mp4',24,35,len(inst.ts))
if __name__=='__main__':
    if 'film' in sys.argv:film(Path(os.environ['W']))
    else:probe(Path(os.environ['W']),sys.argv[1:])
