from pathlib import Path
import sys,math,time,cv2
from math import sin,cos,radians
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'chapter-eight-curvature-clock'))
from lens import shot,np,Image,C,G,H,R0,R1
from build import scene
from release import Z,HALF
cv2.setNumThreads(4)
original=shot.source
def align_faces(frag):
    # Roll B by pi. The two common tangents now coincide in the world frame.
    start=frag.index('// Front / back face and rounded rim conventions')
    end=frag.index('void enter(',start)
    frag=frag[:start]+"""// The two tangents are +X, -Z at both ends.
vec3 toCommon(int m,vec3 x){return vec3(x.x,-x.z,m==0?x.y:-x.y);}
vec3 toWorld(int m,vec3 v){return vec3(v.x,m==0?v.z:-v.z,-v.y);}
"""+frag[end:]
    frag=frag.replace('Leg b=a;','''float roll=row==12?1.:-1.;
        m*=roll;bar.xy*=roll;
        Leg b=a;''')
    assert 'm*=roll' in frag
    return frag
def source():
    frag=original().replace('plate(a,12,h);plate(a,13,h);','plate(a,12,h);plate(a,13,h);boxHit(a,obj(16,0).yzw,obj(16,5).xyz,16,h);').replace('if(hit.row<14){','if(hit.row<14||hit.row==16){')
    assert 'boxHit(a,obj(16,' in frag and 'hit.row==16' in frag
    return align_faces(frag)
shot.source=source
center=(-8.9,-3.18+Z,0.)
size=2*HALF
def az(k):
    # Integrate a quintic velocity ramp. Positive right-handed yaw about +Y is CCW from overhead.
    a,b=488,560
    u=(k-a)/(b-a)
    f=0 if k<a else (k-(a+b)/2) if k>=b else (b-a)*u**4*(2.5+u*(-3.+u))
    return -2.015+radians(5.5)*f/60
def pose(k):
    return (-8.9+9.55*sin(az(k)),.12,9.55*cos(az(k)))
class Camera(shot.Shot):
    def __init__(self,width):
        super().__init__(width)
        self.p['budget'].value=3072
        item=next(o for o in scene['objects'] if o['id']=='loopClock')
        mat=np.zeros((17,18,4),'f4')
        mat[:16]=shot.bodies()
        # The two cap markers and letter plate are part of the B mouth.
        for idx in (10,11,13):
            mat[idx,0,1]=2*center[0]-mat[idx,0,1]
            mat[idx,0,3]*=-1
            mat[idx,2:5,1::2]*=-1
            mat[idx,12,:3]=mat[idx,2:5,1:]@[-.4,.85,.3]
        row=mat[16]
        row[0,1:]=center
        row[2:5,1:]=np.eye(3)
        row[5,:3]=HALF
        row[6]=[*item['color'],0]
        row[12,:3]=[-.4,.85,.3]
        self.mat=self.ctx.texture((18,17),4,data=mat.tobytes(),dtype='f4')
        self.mat.use(0)
    def draw(self,k):
        self.pose(pose(k),1.65,103,0)
        self.shoot((k-664)/60)
        rgb=self.capture()
        stats=self.report()
        top=cv2.minMaxLoc(stats[:,:,0])[1]
        err=cv2.minMaxLoc(stats[:,:,2])[1]
        assert not top and err<1.e-3 and np.isfinite(stats).all(),(k,top,err)
        return rgb,err
if __name__=='__main__':
    s=Camera(1920)
    sheet=Image.new('RGB',(1440,810))
    for j,k in enumerate([480,565,610,663]):
        start=time.time()
        rgb,err=s.draw(k)
        print(k,round(math.degrees(az(k)),3),pose(k),round(time.time()-start,3),err)
        pic=Image.fromarray(rgb)
        sheet.paste(pic.resize((720,405),Image.Resampling.LANCZOS),(j%2*720,j//2*405))
        if k==663:pic.crop((740,30,1180,962)).save(w/'focus.png')
    sheet.save(w/'orbit.jpg',quality=94,subsampling=0)
