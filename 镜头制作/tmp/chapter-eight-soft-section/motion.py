from pathlib import Path
import numpy as np, sys, json,math
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from math import atan2,sin,cos,atan,pi
p=Path(__file__).resolve().parent
folder=Path((p/'scratch.txt').read_text('utf8'))
cfg=json.loads((p/'original.json').read_text('utf8'))
n=cfg['n']
R=cfg['initial_radius'];a=cfg['half_depth']
D=2.55
N=621
def ease(k,start,end):
    u=min(max((k-start)/(end-start),0.),1.)
    return u**3*(10+u*(-15+6*u))
def mix(a,b,r):return (1.-r)*a+r*b
def topology():
    mesh=np.load(folder/'saved_mesh.npz')
    grid=mesh['indices']
    # Alternating body diagonals of the FEM source give the two matching
    # triangles on each face. Grid coordinates retain the integer edge lines.
    verts=[];tris=[];groups=[]
    def face(which,side):
        m=len(verts)
        U=(which+1)%3;V=(which+2)%3
        ij=np.array(np.meshgrid(np.arange(n+1),np.arange(n+1),indexing='ij')).reshape(2,-1).T
        pos=np.roll(np.c_[np.full(len(ij),side),ij],which,axis=1)
        ids=grid[tuple(pos.T)]
        assert ids.min()>=0
        verts.extend(np.c_[ids,ij])
        for i in range(n):
            for j in range(n):
                q0=i*(n+1)+j
                quad=[q0,q0+n+1,q0+n+2,q0+1]
                if (i+j)%2:quad=quad[1:]+quad[:1]
                if side==0:quad=quad[::-1][1:]+quad[::-1][:1]
                # x increases towards the ghost half.
                ghost=False if which==0 and side==n//2 else pos[q0,0]>=n//2
                groups.extend([int(ghost)]*2)
                tris.extend([[m+quad[b] for b in t] for t in ((0,1,2),(2,3,0))])
    for ax in range(3):
        for v in (0,n):face(ax,v)
    face(0,n//2)
    verts=np.array(verts,'<f4');ts=np.array(tris,'<u2');sel=np.array(groups,dtype=bool)
    assert sel.sum()==6*n*n and (~sel).sum()==8*n*n
    verts.tofile(p/'verts.bin')
    np.vstack((ts[~sel],ts[sel])).tofile(p/'indices.bin')
    return dict(nv=len(mesh['ref']),triCount=[int((~sel).sum()*3),int(sel.sum()*3)])
def timeline():
    # Global time is the exterior B clock. A follows its own integrated clock
    # and looks through to a *different* event at B.
    knots=[0,48,121,197,231,282,304,355,389,423,464,499,538,578,609,620]
    sec=[0,.013,.067,.153,.181,.223,.255,.545,.805,1.18,1.82,2.61,3.64,4.64,4.98,5.]
    t=PchipInterpolator(knots,sec)(np.arange(N))
    smooth=gaussian_filter1d(t,3,mode='nearest')
    return 5*(smooth-smooth[0])/(smooth[-1]-smooth[0])
def prepare():
    topo=topology()
    g=np.load(p/'saved.npy')
    assert g[-1,5]==5.
    frames=np.memmap(folder/'saved.bin',dtype='<f4',mode='r',shape=(len(g),topo['nv'],4))
    def idx(t,col=5):
        return float(np.interp(t,g[:,col],np.arange(len(g))))
    def state(i):
        lo=min(int(i),len(g)-2)
        return mix(frames[lo],frames[lo+1],np.float32(i-lo))
    T=timeline()
    # Track along Z only, with centered lateral position. Low-pass residual
    # deformation rather than adding a bob at the vibration frequency.
    times=g[:,5]
    ext=np.array([idx(t) for t in T])
    primary=np.array([idx(t,1) for t in T])
    speed=np.gradient(T)*60
    bcenter=[]
    for i in ext:
        z=state(i)[:,2]
        bcenter.append((float(z.min())+float(z.max()))*.5)
    baseline=3.058*T-1.22
    smooth=baseline+gaussian_filter1d(bcenter-baseline,10,mode='nearest')
    framespec=[]
    for k,t in enumerate(T):
        enter=ease(k,39,133);pan=ease(k,204,299)
        widen=ease(k,191,246);tighten=ease(k,255,337)
        ax=primary[k];bx=ext[k]
        if t>g[-1,1]:assert pan==1
        lam=float(np.interp(t,g[:,1],g[:,0]))
        remote=float(np.interp(t,g[:,5],g[:,0]))
        eyeZ=4.02+.26*np.logaddexp(0,(smooth[k]-2.21)/.26)
        eyeY=.80+.13*ease(k,316,455)-.40*ease(k,469,609)
        aimA=-lam*float(state(ax)[:,2].mean())
        aimB=smooth[k]
        ryaw=atan2(-D,eyeZ-aimA)
        byaw=atan2(D,eyeZ-aimB)
        yaw=mix(ryaw*enter,byaw,pan)
        va=atan2(eyeY,math.hypot(D,eyeZ-aimA))
        vb=atan2(eyeY,math.hypot(D,eyeZ-aimB))
        pitch=-mix(mix(.115,va+.016,enter),vb+.021+.006*ease(k,410,529),pan)
        tanF=mix(1.62,.301,enter)+.89*widen-.598*tighten+.124*ease(k,332,412)+.078*ease(k,399,533)
        cy=cos(yaw);sy=sin(yaw);cp=cos(pitch);sp=sin(pitch)
        axes=[[cy,0,sy],[-sy*sp,cp,cy*sp],[sy*cp,sp,-cy*cp]]
        cam=dict(state=dict(chart=0,q=[0,eyeY,eyeZ],ruler=1),E=[[0,*q] for q in axes],U=[1,0,0,0],forward=axes[2],up=axes[1],mode='static',coordinateTime=0,properTime=t*cfg['c'],speed=1)
        args=dict(k=k,t=t,clockB=bx,clockA=ax,scale=lam,remote=remote,rate=speed[k],camera=cam,fov=math.degrees(2*atan(tanF)),tan=tanF,axes=axes,eye=cam['state']['q'])
        # The two apertures are on opposite sides of x=0 at all scales.
        # x=0 projects to an exact vertical plane in camera space (evaluated per row).
        framespec.append(args)
    (p/'rig.json').write_text(json.dumps(dict(R=R,a=a,D=D,topo=topo,frames=framespec),separators=(',',':')),'utf8')
if __name__=='__main__':prepare()
