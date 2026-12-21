from pathlib import Path
import json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.interpolate import RegularGridInterpolator

w=Path(__file__).resolve().parent
left,right,top,bottom=566,1354,97,983
xl,xr,upper,lower=819,1101,382,697
g=9.8
metres=8/(lower-upper)


def split(points,step):
    return np.r_[np.concatenate([np.linspace(a,b,round((b-a)/step),endpoint=False) for a,b in zip(points,points[1:])]),points[-1]]


def solve(step):
    xf=split([left,xl,xr,right],step);yf=split([top,upper,lower,bottom],step)
    x=(xf[1:]+xf[:-1])/2;y=(yf[1:]+yf[:-1])/2
    dx=np.diff(xf);dy=np.diff(yf)
    ny,nx=len(y),len(x)
    cells=np.arange(nx*ny).reshape(ny,nx)
    down=cells[1:].copy()
    u=int(np.where(yf==upper)[0][0]);l=int(np.where(yf==lower)[0][0])
    slit=(x>xl)&(x<xr)
    down[u-1,slit]=cells[l,slit];down[l-1,slit]=cells[u,slit]
    a=np.r_[cells[:,:-1].ravel(),cells[:-1].ravel()]
    b=np.r_[cells[:,1:].ravel(),down.ravel()]
    wx=dy[:,None]/((dx[1:]+dx[:-1])/2)
    wy=2*dx[None,:]/(dy[:-1,None]+dy[down//nx])
    weights=np.r_[wx.ravel(),wy.ravel()]
    rhs=np.zeros(cells.size);diag=np.bincount(np.r_[a,b],np.r_[weights,weights],minlength=cells.size)
    potential=lambda q:g*metres*(bottom-q)
    for edges,weight,val in [(cells[0],2*dx/dy[0],potential(top)),(cells[-1],2*dx/dy[-1],0),
                             (cells[:,0],2*dy/dx[0],potential(y)),(cells[:,-1],2*dy/dx[-1],potential(y))]:
        diag[edges]+=weight;rhs[edges]+=weight*val
    mat=coo_matrix((np.r_[-weights,-weights,diag],(np.r_[a,b,cells.ravel()],np.r_[b,a,cells.ravel()])),
                   shape=(cells.size,cells.size)).tocsr()
    phi=spsolve(mat,rhs)
    residual=max(abs(mat@phi-rhs))
    p=phi.reshape(ny,nx)
    # Normal flux on each side uses its actual neighbour across the identified slits.
    gy_down=(phi[down]-p[:-1])*2/(dy[:-1,None]+dy[down//nx])
    gy_up=np.empty_like(p)
    gy_up[0]=(p[0]-potential(top))*2/dy[0]
    gy_up.ravel()[down.ravel()]=gy_down.ravel()
    gy_down=np.vstack([gy_down,(0-p[-1])*2/dy[-1]])
    gy=(gy_down+gy_up)/2
    gx=np.gradient(p,x,axis=1)
    return x,y,p,-gx,-gy,residual,u,l


class SegmentField:
    def __init__(self,solution):
        x,y,p,fx,fy,_,u,l=solution
        self.patches=[]
        for s in (slice(None,u),slice(u,l),slice(l,None)):
            self.patches.append(RegularGridInterpolator((y[s],x),np.stack([p[s],fx[s],fy[s]],axis=-1),
                                     bounds_error=False,fill_value=None))
    def __call__(self,q):
        band=int(q[1]>=upper)+int(q[1]>=lower)
        return self.patches[band]([q[1],q[0]])[0]


def segments(field,seed,sign=1):
    p=np.array(seed,dtype=float);pieces=[[p.tolist()]]
    def unit(q):
        v=field(q)[1:]
        return sign*v/max(np.linalg.norm(v),1e-12)
    for k in range(1200):
        h=2.5
        if np.linalg.norm(field(p)[1:])<.0005:break
        direction=unit(p)
        # Stop exactly on an identified face before advancing on its paired side.
        crossed=False
        for y0,y1 in [(upper,lower),(lower,upper)]:
            if abs(direction[1])<1e-10:continue
            t=(y0-p[1])/direction[1];xx=p[0]+t*direction[0]
            if 0<t<=h and xl<xx<xr:
                pieces[-1].append([xx,y0])
                p=np.array([xx,y1+np.sign(direction[1])*.015])
                pieces.append([p.tolist()]);crossed=True;break
        if crossed:continue
        mid=unit(p+.5*h*direction)
        q=p+h*mid
        if not (left+1<q[0]<right-1 and top+1<q[1]<bottom-1):break
        if direction@mid<.75 or direction@unit(q)<.35:break
        # Stagnation at the seam saddle terminates a field line.
        if sign*(field(q)[0]-field(p)[0])>.008:break
        pieces[-1].append(q.tolist());p=q
    return [piece for piece in pieces if len(piece)>3]


def build():
    fine=solve(2);coarse=solve(4);f=SegmentField(fine);c=SegmentField(coarse)
    x,y,p,fx,fy,res,u,l=fine
    xx,yy=np.meshgrid(np.arange(left+.5,right),np.arange(top+.5,bottom))
    values=np.empty(xx.shape)
    for i,mask in enumerate([yy<upper,(yy>=upper)&(yy<lower),yy>=lower]):
        values[mask]=f.patches[i](np.c_[yy[mask],xx[mask]])[:,0]
    samples=[[px,py] for px in range(left+12,right-12,19) for py in range(top+12,bottom-12,21)]
    rms=np.sqrt(np.mean([(f(q)[0]-c(q)[0])**2 for q in samples]))
    seeds=[(x,top+2) for x in np.linspace(left+13,right-13,17)]
    # The fixed side boundary also admits streamlines below the midplane.
    for sy in range(175,960,69):
        for sx,sign in [(left+2,1),(right-2,-1)]:
            if f([sx,sy])[1]*sign>.02:seeds.append((sx,sy))
    lines=[line for seed in seeds for line in segments(f,seed)]
    # The inner faces can carry an upwards field; seeding only the outer
    # boundary under-represents these families and the two axial saddles.
    seeds_inside=[(x,(upper+lower)/2) for x in (873,918,960,1002,1047)]
    seeds_inside += [(x,upper+15) for x in (852,905,960,1015,1068)]
    original_count=len(lines)
    existing=[np.asarray(line)[::3] for line in lines]
    for seed in seeds_inside:
        if min(np.linalg.norm(pts-np.asarray(seed),axis=1).min() for pts in existing)<8:continue
        reverse=segments(f,seed,-1)
        forward=segments(f,seed,1)
        back=[piece[::-1] for piece in reverse[::-1]]
        if back and forward:
            back[-1]=back[-1][:-1]+forward.pop(0)
        for piece in back+forward:
            pts=np.array(piece)
            # Keep the original sampling density outside the two mouths.
            central=(pts[:,0]>xl-86)&(pts[:,0]<xr+86)&(pts[:,1]>upper-33)&(pts[:,1]<lower+33)
            for chunk in np.split(pts,np.where(central[:-1]!=central[1:])[0]+1):
                if len(chunk)<7 or not np.any((chunk[:,1]>upper)&(chunk[:,1]<lower)):continue
                if max(np.ptp(chunk,axis=0))<22:continue
                lines.append(chunk.tolist())
                existing.append(chunk[::3])
    assert res<1e-8 and rms<.45 and len(lines)>=15,(res,rms,len(lines))
    np.save(w/'potential.npy',values)
    (w/'lines.json').write_text(json.dumps(lines,separators=(',',':')),'utf8')
    (w/'outer-count.txt').write_text(str(original_count),'utf8')
    print('cells',p.shape,'stencil residual',res,'2px versus 4px RMS J/kg',rms,'line pieces',len(lines),
          'potential extrema',values.min(),values.max(),'center force',f([960,540])[1:]/metres)


if __name__=='__main__':build()
