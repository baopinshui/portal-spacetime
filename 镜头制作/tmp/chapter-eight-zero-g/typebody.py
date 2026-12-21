"""Build the impactor and its render mesh from the original title alpha in Premiere."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'chapter-eight-burst'))
from motion import *
from scipy.spatial import ConvexHull
import produce as parent
from burst import Draw
focal=1500.
height=625.
textScale=1-height/focal
thickness=46.
active=8
drift=1800.
hz=1200
steps=hz//60
endstep=100
def extrude(layer):
    mask=np.uint8(layer[:,:,3]>150)
    paths,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    loops=[]
    for p in paths:
        if cv2.contourArea(p)<4:continue
        outline=cv2.approxPolyDP(p,1.05,True)[:,0,:].astype(float)
        if len(outline)>=3:loops.append(outline+np.array([.5-960,.5-540]))
    # Sweep the contours one pair of consecutive vertex heights at a time.
    # Odd/even filling includes islands and counter spaces from the actual type.
    edges=[]
    for poly in loops:
        for a,b in zip(poly,np.roll(poly,-1,axis=0)):
            if a[1]==b[1]:continue
            edges.append((a,b) if a[1]<b[1] else (b,a))
    ys=np.unique(np.vstack(loops)[:,1])
    polys=[];prev={}
    for y0,y1 in zip(ys,ys[1:]):
        row=[]
        for a,b in edges:
            if a[1]<=y0 and b[1]>=y1:
                dx=(b[0]-a[0])/(b[1]-a[1])
                row.append((a[0]+dx*(y0-a[1]),a[0]+dx*(y1-a[1])))
        row.sort(key=lambda p:p[0]+p[1])
        assert len(row)%2==0
        end={}
        for (x0,x1),(x2,x3) in zip(row[::2],row[1::2]):
            if x2-x0+x3-x1<.00001:continue
            trap=np.array([[x0,y0],[x2,y0],[x3,y1],[x1,y1]])
            trap=cv2.convexHull(trap.astype('f4')).reshape(-1,2)
            key=tuple(np.round([x0,x2],4))
            j=prev.get(key)
            if j is not None:
                hull=cv2.convexHull(np.vstack([polys[j],trap])).reshape(-1,2)
                if cv2.contourArea(hull)<cv2.contourArea(polys[j])+cv2.contourArea(trap)+.003:
                    polys[j]=hull
                else:j=None
            if j is None:
                j=len(polys)
                polys.append(trap)
            end[tuple(np.round([x1,x3],4))]=j
        prev=end
    def xyz(p,z):
        return np.c_[p*textScale,np.full(len(p),z)]
    mesh=[]
    def triangles(p,n):
        for j in range(1,len(p)-1):
            for idx in (0,j,j+1):mesh.append([*p[idx],*n])
    solids=[]
    for p in polys:
        front=xyz(p,0)
        rear=xyz(p,-thickness)
        triangles(front,[0,0,1])
        triangles(rear,[0,0,-1])
        if cv2.contourArea(p)>.25:
            solids.append(np.vstack([front,rear]).flatten().round(5).tolist())
    for poly in loops:
        for p,q in zip(poly,np.roll(poly,-1,axis=0)):
            d=q-p
            n=np.array([-d[1],d[0],0.])/np.linalg.norm(d)
            a=xyz(np.array([p,q]),0)
            b=xyz(np.array([q,p]),-thickness)
            triangles(np.vstack([a,b]),n)
    return solids,np.array(mesh,np.float32),mask
def pose(k):
    # All strokes fly together. Linear approach, braking to a short overshoot
    # and a damped return of the type to its original screen size and alignment.
    v=57.0+drift/60.
    t=k-11
    coast=2.0
    strike=-44+drift*(11-active)/60.
    distance=height-strike+17
    dur=2*(distance/v-coast)
    u=max(0,min(1,(t-coast)/dur))
    z=strike+v*(min(t,coast)+dur*(u-u**3+.5*u**4))
    bounce=max(0,t-coast-dur)
    z-=17*(1-np.exp(-bounce/5.3)*(np.cos(bounce*.5)+np.sin(bounce*.5)/2.65))
    q=(height-z)/(height-strike)
    rot=Rotation.from_rotvec(q*np.array([-.083,.078,-.045]))
    return np.r_[q*np.array([-24.,45.]),z,rot.as_quat()]
@lru_cache(None)
def ink(word):
    # Reference frames recorded after the original landing motion has settled.
    f={'广相':50,'':97,'传送门':148}[word]
    layer=still(f,edit.media/edit.chapter,True)
    return extrude(layer)
def build():
    cells=grid()
    xy=(cells[:,:2]+cells[:,2:])*.5-[960.,540.]
    init=np.c_[xy,np.full(len(xy),-21.)]
    ext=np.c_[(cells[:,2:]-cells[:,:2])*.5,np.full(len(xy),21.)]
    shapes,triangles,mask=ink('广相')
    kframes=np.arange(active*steps,(endstep*steps)+1)/steps
    object_motion=np.array([pose(f) for f in kframes])
    scene={'centers':init.tolist(),'half':ext.tolist(),'title':shapes,'poses':object_motion.tolist(),'hz':hz,'start':active,'focal':focal}
    print('colliders',len(shapes),'verts',len(triangles),'z',object_motion[::20,2][:20])
    scene['drift']=drift
    (root/'scene.json').write_text(json.dumps(scene,separators=(',',':')),'utf8')
    save('mask.png',mask*255)
if __name__=='__main__':build()
