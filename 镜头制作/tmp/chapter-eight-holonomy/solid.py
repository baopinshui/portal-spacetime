"""Generate straight-edged extrusions in em units. Local axes right, up, back."""
from pathlib import Path
import math
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen

class Outline(BasePen):
    def __init__(self,gs,em):
        super().__init__(gs)
        self.em=em
        self.paths=[]
    def _moveTo(self,p):
        self.path=[p]
    def _lineTo(self,p):
        if p!=self.path[-1]:self.path.append(p)
    def _qCurveToOne(self,b,c):
        a=self.path[-1]
        # Quadratic chord error <= 0.00025 em.
        n=max(1,math.ceil(math.sqrt(math.hypot(*(i-2*j+k for i,j,k in zip(a,b,c)))*1000/self.em)))
        for i in range(1,n+1):
            u=i/n
            self._lineTo(tuple((1-u)**2*x+2*u*(1-u)*y+u*u*z for x,y,z in zip(a,b,c)))
    def _closePath(self):
        if self.path[0]!=self.path[-1]:self.path.append(self.path[0])
        if len(self.path)>3:self.paths.append(np.array(self.path,dtype=float)/self.em)

def extrusion():
    font=TTFont('C:/Windows/Fonts/msyhbd.ttc',fontNumber=0)
    gs=font.getGlyphSet()
    cmap=font.getBestCmap()
    em=font['head'].unitsPerEm
    penX=0
    verts=[]
    # Retain one baseline for the whole line.
    for ch in '第八节　大小的和乐——Weyl几何':
        name=cmap[ord(ch)]
        adv=font['hmtx'][name][0]/em
        sx=.46 if ch=='　' else .53 if ch=='—' else 1.
        adv*=sx
        g=Outline(gs,em)
        gs[name].draw(g)
        cx=penX+adv/2
        penX+=adv
        if not g.paths:continue
        seg=[]
        def quad(a,b,c,d,n):
            for x,y,z in (a,b,c,a,c,d):
                verts.append((x,y,z,cx,*n))
        for path in g.paths:
            path[:,0]*=sx
            path-=[adv/2,.38]
            for (x,y),(X,Y) in zip(path,path[1:]):
                dx,dy=X-x,Y-y
                l=math.hypot(dx,dy)
                if not l:continue
                # Microsoft YaHei has clockwise outer contours, holes wind oppositely.
                quad((x,y,0),(X,Y,0),(X,Y,1),(x,y,1),(-dy/l,dx/l,0))
                if y!=Y:seg.append((x,y,X,Y))
        # Horizontal slabs split on every outline vertex. Intersect directed
        # boundaries once per slab, using the non-zero winding rule for holes.
        levels=sorted({e for _,a,_,b in seg for e in (a,b)})
        for lo,hi in zip(levels,levels[1:]):
            active=[]
            for x,y,X,Y in seg:
                if min(y,Y)>lo or max(y,Y)<hi:continue
                slope=(X-x)/(Y-y)
                a=x+(lo-y)*slope;b=x+(hi-y)*slope
                active.append((a+b,a,b,1 if Y>y else -1))
            wind=0
            for _,a,b,d in sorted(active):
                if wind==0:L,U=a,b
                wind+=d
                if wind==0:
                    quad((L,lo,0),(U,hi,0),(b,hi,0),(a,lo,0),(0,0,-1))
                    quad((L,lo,1),(a,lo,1),(b,hi,1),(U,hi,1),(0,0,1))
            assert not wind
    v=np.asarray(verts,dtype='<f4')
    v[:,3]-=penX/2
    v.tofile(Path(__file__).with_name('mesh.bin'))
    print('advance',penX,'height',np.ptp(v[:,1]),'triangles',len(v)//3,'mesh',v.nbytes)
if __name__=='__main__':extrusion()
