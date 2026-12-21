from base_gel import *
import time,zlib,struct,bisect
from functools import lru_cache
V=np.array
def unit(x):return x/np.linalg.norm(x)
def mix(a,b,t):return a+(b-a)*t
def shader():
 s=sc.shader()
 valid=(w.parents[1]/'material-view/rim.glsl').read_text('utf8')
 s=s[:s.index('// In the thin limit')]+valid[valid.index('bool rmValid'):valid.index('void rmQuery')]+(w/'gel.glsl').read_text()+s[s.index('vec3 toCommon('):]
 s=s.replace('if(movingBlock){part(a.p,a.d,0,path,h);part(a.p,a.d,1,path,h);}', '''if(preFlight){
        vec3 mid=cA+vec3(-2.,0.,.73)+lead;
        boxHit(a,mid,vec3(.44),16,h);
        if(h.row==16){gelUV=(a.p+h.t*a.d-mid)*vec3(-1,1,1);onCrack=false;gelN=h.n;gelD=a.d;}
    }
    if(query(1,a.p-cA-(roots[0]>=0?lead*vec3(-1,1,1):lead),a.d,path,h.t))h.row=16;
    if(query(0,(a.p-cB)*vec3(-1,-1,1)+vec3(-6,0,0)-lead,a.d*vec3(-1,-1,1),path,h.t))h.row=16;''')
 s=s.replace('D=(1.+beta*bodyD.z)/sqrt(1.-beta*beta);color=blockColor(dist,hit);','color=gelColor(dist+hit.t);')
 s=s[:s.index('            if(uParams.y==0.)')]+'''            enter(m,q,v,t,chart);
        }else{
'''+s[s.index('            bool rim=chart==3;'):]
 s=s.replace('if(across<=chord){','''if(roots[sig>0.?2:3]>=0){
                    vec3 r=q,d=v;int ch=chart;rimToFace(ch,r,d,sig);
                    if(throat(r,d,ch,min(chord,across),dist)){color=gelColor(dist);done=true;break;}
                }
                if(across<=chord){''')
 s=s.replace('q+=v*stepLen;dist+=stepLen;', '''if(throat(q,v,chart,stepLen,dist)){color=gelColor(dist);done=true;break;}
                q+=v*stepLen;dist+=stepLen;''')
 s=s.replace('if(boundary||segmentOnly)break;', 'if(boundary||segmentOnly||queryBend)break;').replace('void pgMotionTransit(', 'bool queryBend;void pgMotionTransit(')
 s=s.replace('forceOn=false;', 'forceOn=false;queryBend=roots[4]>=0;')
 s=s.replace('q=Z.yzw;t=Z.x;', '''if(queryBend&&inBend(q,pgCoord(G,frame).yzw,Z.yzw,K.yzw,ds,dist)){color=gelColor(dist);done=true;break;}
            q=Z.yzw;t=Z.x;''')
 return s
@lru_cache(2)
def packet(c,j):
 f=folder/cases[c]/manifests[c]['packets'][j]['file']
 b=zlib.decompress(f.read_bytes(),31)
 assert b[:8]==b'PMATLAS1'
 n=struct.unpack('<I',b[8:12])[0];m=json.loads(b[12:12+n])
 out=[]
 for name in ['tree','position','labels','material']:
    field=m['arrays'][name];i=12+n+field['offset']
    out.append(memoryview(b)[i:i+field['bytes']])
 return m,out
class Scene(sc.Camera):
 def __init__(self,scale):
    old=sc.shader
    code=shader()
    sc.shader=lambda:code
    try:super().__init__(scale)
    finally:sc.shader=old
    self.buffers=[];self.current=None
    for i in range(4):
        buf=self.ctx.buffer(reserve=16,dynamic=True);buf.bind_to_storage_buffer(i+2);self.buffers.append(buf)
    self.p['showCaps'].value=False
 def render(self,pose,a,c=-1,t=0):
    p=self.p;buf=self.buf
    A,B,ra,rb,_=sc.layout(950)
    A[1]=B[1]=-1.5+a
    eye,f,r,fov=pose
    for name,val in [('camera',eye),('forward',f),('rightDir',r),('upDir',np.cross(r,f)),('cA',A),('cB',B),('uParams',[2.,a,2*a/pi])]:p[name].value=tuple(val)
    p['uTanHalfFov'].value=tan(radians(fov/2))
    p['seconds'].value=612/60+t
    for i,(q,M) in enumerate([(A,ra),(B,rb)]):
        p[['Arot','Brot'][i]].write(M.T.astype('f4').tobytes())
        sign=1-2*i
        j=12+i
        buf[j,0,1:]=[0.,0.,-sign*(2.7+a)]
        buf[j,2:5,1:]=M.T
        buf[j,12,:3]=M.T@[-.4,.85,.3]
    self.mat.write(buf.tobytes())
    p['preFlight'].value=c==0 and t<0
    if c<0 or (c==0 and t<0):
        p['roots'].value=[-1]*5
        p['lead'].value=(0.,0.,-3*t)
    else:
        j=max(0,bisect.bisect_right(manifests[c]['samples'],t)-1)
        m,data=packet(c,j)
        if self.current!=(c,j):
            for i,(u,b) in enumerate(zip(self.buffers,data)):
                if u.size<len(b):u.orphan(len(b)+262144)
                u.write(b)
                u.bind_to_storage_buffer(i+2)
            self.current=(c,j)
        p['roots'].value=m['roots'] if t>=0 or c==2 else [-1,m['roots'][1],-1,-1,-1]
        p['spanInv'].value=1/(m['end']-m['start'])
        p['phase'].value=(max(t,0.)-m['start'])/(m['end']-m['start'])
        p['lead'].value=tuple(min(t,0.)*V([[0.,0.,-3.],[3.,0.,0.],[3.,0.,0.]])[c])
    self.va.render(vertices=3)
    if self.scale==2:return self.get(1920)
    im=np.frombuffer(self.fbo.read(components=3,alignment=1),np.uint8).reshape(1080,1920,3)[::-1]
    data=np.frombuffer(self.fbo.read(components=4,attachment=1,dtype='f4'),np.float32).reshape(1080,1920,4)
    return im,data.max(axis=(0,1))
def look(eye,at,fov):
 f=unit(at-eye)
 return eye,f,unit(np.cross(f,[0.,1.,0.])),fov
edge=V([-15.15,-1.41,0.])
def test():
 cam=Scene(int(sys.argv[1]));ts=[-.12,0,.16,.30,.48,.75]
 out=Image.new('RGB',(1440,1620))
 for i in range(18):
    c=i//6;t=ts[i%6]
    pose=look(edge+V([-2.25,1.43,2.28]),edge+V([0.,0.,.15]),62.)
    before=time.time()
    im,stats=cam.render(pose,.09,c,t)
    print(i,t,round(time.time()-before,3),stats,flush=True)
    img=Image.fromarray(im)
    img.save(f't{i}.jpg',quality=92)
    out.paste(img.resize((480,270)),(i%3*480,i//3*270))
    out.save('test.jpg',quality=92)
if __name__=='__main__':test()
