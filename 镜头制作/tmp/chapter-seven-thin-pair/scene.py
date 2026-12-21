from pathlib import Path
from functools import lru_cache
import math,sys,os,json,copy
import numpy as np
w=Path(__file__).resolve().parent
prev=w.parent/'chapter-seven-voxel-exit'
sys.path.insert(0,str(prev))
import shot as debris
from shot import film,prior,e,axes,unit
base=119105;total=1350;depart=1049;slide=327;slide_end=394
cases={'soft':(48,71/60),'hard':(32,264/240)}
scale=91.28341465858183
told=debris.clock(debris.finish-1)
oldb,oldR,_,_,psi0,theta0=film.pose(told)
def dist(k):
    return k/60-.72*film.ramp(k,570,620)+.72*film.ramp(k,979,1049)
def time_at(k,case):
    return cases['soft'][1]+dist(k)-dist(depart)+(cases[case][1]-cases['soft'][1])*e(k,810,depart)
def angles(k,case):
    join=e(k,39,278);t=time_at(k,case)
    return (1-join)*(theta0+film.omega*.85*(k+1)/60)+join*film.omega*t, psi0*(1-e(k,42,271))
def rotY(th):
    c,s=np.cos(th),np.sin(th);return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rotZ(th):
    c,s=np.cos(th),np.sin(th);return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def placement(k,case):
    th,psi=angles(k,case);ry=rotY(th);R=ry@rotZ(psi);b=ry[:,0]*3
    # For optical transport the rates belong to the physical trajectory. During the
    # opening move the timeline runs back through the old orientation to put the scene in place.
    spin=film.omega; v=-3*spin*ry[:,2]
    ang=R.T@np.array([0.,spin,0.]);acc=R.T@(-3*spin*spin*ry[:,0])
    return b,R,v,ang,acc,np.diag([-1,1,1])@rotZ(-psi),ry@np.diag([1,1,-1])
class Mesh:
    def __init__(self,case):
        self.n=cases[case][0];out=w/(case+'_data');self.out=out
        self.times=np.load(out/'times.npy');self.ref=np.load(out/'rest.npy');self.case=case
        self.diag=np.load(out/'diagonal.npy') if case=='soft' else np.zeros((6,self.n,self.n))
    @lru_cache(5)
    def sample(self,i):
        with np.load(self.out/f'{i:04}.npz') as z:return z['q'],z['stress']
    def state(self,k,t):
        n=self.n
        if t < self.times[0]:
            th=angles(k,self.case)[0];c,s=np.cos(th),np.sin(th)
            ref=self.ref;q=ref.copy();q[...,0]=c*(3+ref[...,0])-s*ref[...,2]-3
            q[...,2]=-s*(3+ref[...,0])-c*ref[...,2]
            sig=np.zeros((6,n,n,2) if self.case=='soft' else q.shape[:-1],np.float32)
        else:
            i=min(len(self.times)-2,np.searchsorted(self.times,t,side='right')-1)
            a=(t-self.times[i])/(self.times[i+1]-self.times[i]);assert -.00001<=a<=1.00001
            q0,s0=self.sample(i);q1,s1=self.sample(i+1);q=q0*(1-a)+q1*a;sig=s0*(1-a)+s1*a
        return q.astype('f4'),sig
    def texture(self,q,sig):
        n=self.n
        def bounds(lo,hi):
            arr=np.stack([lo,hi],axis=-2).reshape(-1,3);out=np.zeros((len(arr),4),'f4');out[:,:3]=arr;return out
        # Cells inside a tile share nodes. Reduce once, then reduce the resulting tile bounds.
        celllo=np.minimum.reduce((q[:,:-1,:-1],q[:,1:,:-1],q[:,:-1,1:],q[:,1:,1:]))
        cellhi=np.maximum.reduce((q[:,:-1,:-1],q[:,1:,:-1],q[:,:-1,1:],q[:,1:,1:]))
        def reduce(a,nsize,minmax):
            m=a.shape[1]//nsize;return minmax(a.reshape(6,m,nsize,m,nsize,3),axis=(2,4))
        tlo=reduce(celllo,4,np.min);thi=reduce(cellhi,4,np.max)
        glo=reduce(tlo,4,np.min);ghi=reduce(thi,4,np.max)
        flo=glo.min(axis=(1,2));fhi=ghi.max(axis=(1,2))
        verts=np.zeros((6,n+1,n+1,4),'f4');verts[...,:3]=q
        cells=np.zeros((6,n,n,4),'f4');cells[...,2]=self.diag
        if self.case=='soft':cells[...,:2]=sig
        else:verts[...,3]=sig;cells[...,:2]=-1
        raw=np.concatenate([bounds(flo.min(0),fhi.max(0)),bounds(flo,fhi),bounds(glo,ghi),bounds(tlo,thi),verts.reshape(-1,4),cells.reshape(-1,4)])
        pad=(-len(raw))%1024;return np.pad(raw,((0,pad),(0,0))).reshape(-1,1024,4)
def camera(k,q,qa):
    mid=(q.max(axis=(0,1,2))+q.min(axis=(0,1,2)))*.5
    cube=film.A+qa@mid
    opening=film.A+np.array([.12,.13,.35])
    seteye=film.A+np.array([-1.18,1.67,-6.25]);setaim=.7*opening+.3*cube
    closing=e(k,376,730);swing=e(k,990,1349)
    offset=np.array([-2.75-.22*swing,1.15+.18*swing,-2.20+.15*swing])
    # The exit-side observer sees the approaching body through A and follows it
    # directly in the same inertial exterior after the last material element exits.
    eye=(1-closing)*seteye+closing*(cube+offset)
    focus=(1-closing)*setaim+closing*(cube+np.array([.09,.075,0.]))
    end_axes=axes(focus-eye)
    if k>=289:return eye,end_axes
    t=debris.clock(debris.finish+k)
    init,oldaxes=debris.camera(debris.finish+k,t)
    shift=debris.bulk*(.85*k/60-.58*(1.-math.exp(-.85*k/(60*.58))))
    init-=shift
    a=e(k,2,289);arc=math.sin(math.pi*a)**2
    eye=(1-a)*init+a*eye+arc*np.array([-.25,1.25,-2.30])
    oldtarget=init+oldaxes[2]*1.4
    focus=(1-a)*oldtarget+a*focus
    front=unit(focus-eye);up=unit((1-a)*oldaxes[1]+a*np.array([0.,1.,0.]))
    return eye,axes(front,up)
def make(case):
    n=cases[case][0]; mesh=Mesh(case);src=prev/'capture';out=w/case;out.mkdir(exist_ok=True)
    cfg=prior.read(src/'render.json');seed=prior.read(src/'frames.json')
    width=960 if case=='soft' else 1920;cfg['resolution']=[width,1080]
    for tx in cfg['textures']+cfg['cutTextures']:
        p=out/tx['file']
        if not p.exists():os.link(src/tx['file'],p)
    s=(src/'solid.frag').read_text('utf8')
    i=s.index('void shadeObjectHit(');s=s[:i]+(w/'material.glsl').read_text('utf-8-sig')+'\n'+s[i:]
    target='if(filmState.z<7.5&&chart==0)marker(ro,rd,rayDT,best);return best;'
    assert s.count(target)==1;s=s.replace(target,'if(chart==0){if(filmState.z<7.5)marker(ro,rd,rayDT,best);solvedHit(ro,rd,best);}return best;')
    (out/'solid.frag').write_text(s,'utf8');prior.write(out/'render.json',cfg)
    # First nine rows are the standard scene and glyph rows. The tail is the previous debris BVH.
    base_tex=seed[-1]['textures'][-1]
    obj=np.fromfile(src/base_tex['file'],np.float32).reshape(-1,18,4)[:9].copy()
    simple=out/'scene-objects.bin';obj.tofile(simple)
    frames=[];indices=range(slide if case=='soft' else 0,total)
    for k in indices:
        first=not frames;t=time_at(k,case);q,sig=mesh.state(k,t);packed=mesh.texture(q,sig)
        path=f'body-{k:04}.bin';packed.tofile(out/path)
        u=copy.deepcopy({**seed[0]['uniforms'],**seed[-1]['uniforms']} if first else {})
        def vec(name,a):u[name]={'kind':'uniform'+str(len(a))+'fv','args':[list(a)]}
        def mat(name,a):u[name]={'kind':'uniformMatrix3fv','args':[False,a.T.ravel().tolist()]}
        def simple_u(name,a,kind):u[name]={'kind':kind,'args':[a]}
        b,R,v,ang,acc,qa,qb=placement(k,case);eye,ax=camera(k,q,qa)
        for name,val in [('filmB',b),('filmV',v),('filmW',ang),('filmA',acc),('filmWd',[0.,0.,0.]),('filmJ',[0.,0.,0.]),('uCamQ',eye),('uCamForward',[0,*ax[2]]),('uCamUp',[0,*ax[1]]),('uCamRight',[0,*ax[0]])]:vec(name,val)
        mat('filmR',R);mat('uCamRest',ax.T);mat('solvedA',qa);mat('solvedB',qb)
        simple_u('solvedScale',scale,'uniform1f');simple_u('solvedN',n if k>=161 else 0,'uniform1i');simple_u('solvedMesh',2,'uniform1i')
        simple_u('setupFull',int(k<262),'uniform1i')
        simple_u('uTanHalfFov',(.66+.08*e(k,50,270)-.07*e(k,375,700))*width/1920,'uniform1f')
        simple_u('uProperScreenAspect',1080/width,'uniform1f');simple_u('uEpochSeconds',film.epoch+told/60+(k+1)/60,'uniform1f')
        ti=debris.clock(debris.finish+k);vec('filmOut',debris.probe(ti));vec('fractureState',[0,1,.38])
        old=case=='hard' and k<287
        vec('filmState',[0,0,-8 if old else 8,(ti-debris.cross)/60])
        textures=[tx for tx in seed[0]['textures'] if tx['unit']!=0] if first else []
        if old:
            ot=debris.tree(debris.finish+k,ti,obj);op=f'debris-{k:04}.bin';ot.tofile(out/op)
            textures.append(dict(base_tex,file=op,height=len(ot)))
        elif first or (case=='hard' and k==287):textures.append(dict(base_tex,file=simple.name,height=9))
        textures.append(dict(unit=2,width=1024,height=len(packed),components=4,integer=False,file=path))
        frames.append({'uniforms':u,'textures':textures})
    prior.write(out/'frames.json',frames)
if __name__=='__main__':make(sys.argv[1])
