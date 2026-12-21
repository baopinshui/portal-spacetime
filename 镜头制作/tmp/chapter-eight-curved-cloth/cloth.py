"""Two free textile patches with warp, weft, bias, bending and frictional contact."""
from pathlib import Path
import numpy as np,math,os,time
from numba import njit
p=Path(__file__).resolve().parent
N=49
r=1.43
Z=1.58
rs=2.26
h=1.84
b=.276
alpha=.35
d=.029
start=205
end=764
sub=6
dt=1/(82*sub)
width=3.91

@njit(cache=True)
def project(q,x0,y0,z0,side):
    x,y,z=q
    if side==0:
        l=math.sqrt(x*x+y*y+(z-Z)**2)
        if l>=r+d:return
        nx,ny,nz=x/l,y/l,(z-Z)/l
        shift=r+d-l
    else:
        # Inclined coordinates for a saddle. Use analytic gradient of the graph.
        a1=math.cos(2*alpha);a2=math.sin(2*alpha)
        u=a1*x+a2*y;v=a2*x-a1*y
        gap=h+b*(u*x+v*y)-z
        margin=.086
        if gap < -3*d or x*x+y*y>(rs+margin)**2:return
        f=1/math.sqrt(1+4*b*b*(u*u+v*v))
        nx,ny,nz=-2*b*u*f,-2*b*v*f,f
        shift=gap*f+d
        if shift<=0:return
        # Round the cloth's contact around the free edge.
        if x*x+y*y>rs**2:
            rr=math.sqrt(x*x+y*y)
            blend=(rr-rs)/margin
            shift-=margin*(1-math.sqrt(1-blend**2))
            if shift<=0:return
            nx=(1-blend)*nx+blend*x/rr
            ny=(1-blend)*ny+blend*y/rr
            nz*=(1-blend)
            length=math.sqrt(nx*nx+ny*ny+nz*nz)
            nx/=length;ny/=length;nz/=length
    vx=x-x0;vy=y-y0;vz=z-z0
    t=vx*nx+vy*ny+vz*nz
    vx-=nx*t;vy-=ny*t;vz-=nz*t
    drag=min(1.,(.47 if side==0 else .88)*shift/math.sqrt(vx*vx+vy*vy+vz*vz+1e-26))
    q[0]+=shift*nx-drag*vx
    q[1]+=shift*ny-drag*vy
    q[2]+=shift*nz-drag*vz

@njit(cache=True)
def contact(x,bins,links,indices,rad):
    for i in range(len(x)):
        ix,iy,iz=int((x[i,0]+4)/rad),int((x[i,1]+4)/rad),int((x[i,2]+1)/rad)
        t=ix+128*(iy+128*iz)
        indices[i]=t
        for a in (-1,0,1):
            for b1 in (-1,0,1):
                for c1 in (-1,0,1):
                    m=bins[t+a+128*(b1+128*c1)]
                    while m!=-1:
                        dx=x[i,0]-x[m,0];dy=x[i,1]-x[m,1];dz=x[i,2]-x[m,2]
                        norm=dx*dx+dy*dy+dz*dz
                        if norm<rad*rad:
                            f=.48*(rad/math.sqrt(norm)-1)
                            x[i,0]+=f*dx;x[m,0]-=f*dx
                            x[i,1]+=f*dy;x[m,1]-=f*dy
                            x[i,2]+=f*dz;x[m,2]-=f*dz
                        m=links[m]
        links[i]=bins[t];bins[t]=i
    for i in range(len(x)):bins[indices[i]]=-1

@njit(cache=True)
def simulate(side,vert,edges,meta,triples):
    bins=np.full(128**3,-1,np.int32)
    links=np.empty(N*N,np.int32);indices=links.copy()
    frames=np.empty((end-start,N*N,3),np.float32)
    prev=vert.copy();x=vert.copy()
    for k in range(end-start):
        frames[k]=x
        for j in range(sub):
            tmp=prev;prev=x;x=tmp
            damping=math.exp(-dt*(.55+min(1.,max(0.,(k-70)/68))*2.3))
            for i in range(N*N):
                for c in range(3):
                    x[i,c]=prev[i,c]+damping*(prev[i,c]-x[i,c])
                x[i,2]-=dt*dt*7.7
            # Stress-free material metric, diagonals are more compliant than the yarn.
            for it in range(8):
                if it==0 or it==4:
                    for w in range(len(triples)):
                        i,l,n=triples[w]
                        for c in range(3):
                            u=(.0028 if side==0 else .009)*(x[i,c]-2*x[l,c]+x[n,c])
                            x[i,c]-=u;x[l,c]+=2*u;x[n,c]-=u
                backward=(it+j)%2==0
                for t in range(len(edges)):
                    w=len(edges)-1-t if backward else t
                    i,l=edges[w]
                    X=x[i,0]-x[l,0];Y=x[i,1]-x[l,1];zz=x[i,2]-x[l,2]
                    f=meta[w,1]*(1-meta[w,0]/math.sqrt(X*X+Y*Y+zz*zz))
                    X*=f;Y*=f;zz*=f
                    x[i,0]-=X;x[l,0]+=X
                    x[i,1]-=Y;x[l,1]+=Y
                    x[i,2]-=zz;x[l,2]+=zz
                if k>58 and side==1 and (it==1 or it==7):
                    contact(x,bins,links,indices,width/(N-1)*.932)
                for i in range(N*N):project(x[i],prev[i,0],prev[i,1],prev[i,2],side)
    return frames

def patch(side):
    grid=np.arange(N*N).reshape(N,N)
    edges=[];meta=[];triples=[]
    pitch=width/(N-1)
    for v,u in np.ndindex(N,N):
        for di,dj,K in [(1,0,.435),(0,1,.435),(1,1,.19),(-1,1,.19),(2,0,.031),(0,2,.031)]:
            if 0<=v+di<N and 0<=u+dj<N:
                edges.append((grid[v,u],grid[v+di,u+dj]));meta.append((pitch*np.hypot(di,dj),.078 if side==1 and K==.031 else K))
                if di+dj==2 and di*dj==0:
                    triples.append((grid[v,u],grid[v+di//2,u+dj//2],grid[v+di,u+dj]))
    a=np.linspace(-width/2,width/2,N)
    x,y=np.meshgrid(a,a)
    theta=.132 if side==0 else -.095
    z=5.02+.033*np.sin(3.4*x+1.1*y)+.024*np.sin(4*y+.74*x)+.02*x-.025*y
    xyz=np.stack([x*np.cos(theta)-y*np.sin(theta),x*np.sin(theta)+y*np.cos(theta),z],axis=-1)
    return simulate(side,xyz.reshape(-1,3),np.int32(edges),np.float64(meta),np.int32(triples))
if __name__=='__main__':
    t=time.monotonic()
    cloth=[]
    for j in range(2):
        f=patch(j)
        assert np.isfinite(f).all()
        for k in [0,60,100,135,200,350,558]:
            xyz=f[k].reshape(N,N,3)
            strain=np.linalg.norm(np.diff(xyz,axis=0),axis=-1)*(N-1)/width
            print(j,k,xyz.reshape(-1,3).mean(0).round(3),xyz[:,:,2].min().round(3),np.percentile(strain,[0,5,95,100]).round(3),round(time.monotonic()-t,1),flush=True)
        cloth.append(f)
    a=np.stack(cloth,axis=1)
    a.tofile(p/'fabric.bin')
