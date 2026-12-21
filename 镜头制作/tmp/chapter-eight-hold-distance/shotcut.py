from ray import *
from build import gl
def mix(a,b,u):return (1-u)*a+u*b
def rx(d):
    c,s=cos(d),sin(d)
    return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
V=np.array
def thickness(k):return .3*(1-e(k,262,337)+e(k,608,728))
def layout(k):
    u=e(k,131,237);a=thickness(k);d=e(k,128,222)
    tilt=pi*.5*u
    A=V([-8.9-4.25*d,-3.5+.02*(1-u)+a+2*sin(tilt)+.28*sin(pi*u),0.])
    B=V([-8.9+2.05*d,mix(4.82,-1.5+a,e(k,143,243)),0.])
    ra=rx(tilt-pi/2)
    rb=rx(-tilt-pi/2)@np.diag([1.,1.,-1.])
    return A,B,ra,rb,a
def camera(k):
    u=e(k,70,152)
    pan=e(k,107,243)
    turn=e(k,234,460)
    # Finish the small radial move with a continuous velocity at the chosen framing.
    ref=486
    z=e(k,469,ref)
    stop=mix(k,ref,z)
    follow=e(stop,460,625)
    sweep=e(k,285,549)
    az=yaw*(1-e(k,89,240))-.77*sweep-.28*follow-.18*e(k,488,654)+.16*e(k,629,1008)
    target=V([-8.9-1.1*pan-2.8*turn-.65*follow,0.,0.])
    distance=10.9*u-1.93*turn+.84*follow
    eye=target+V([distance*sin(az),-3.18-altura(k)+.63*pan+2.38*turn+1.42*follow,distance*cos(az)])
    aim=e(stop,336,453)*(1-e(stop,483,566))
    elev=pitch(k)-16*e(k,122,248)-19*turn-5*follow-5.3*aim+2.1*e(k,450,503)+3.4*e(k,492,581)+7.3*e(k,565,720)
    az-=.092*e(k,564,732)
    forward=V([-sin(az)*cos(radians(elev)),sin(radians(elev)),-cos(az)*cos(radians(elev))])
    right=V([cos(az),0.,-sin(az)])
    fov=108-40*e(k,129,251)-7*turn+9*follow+3*aim
    return eye,forward,right,fov
def lightspeed(k):return round(5.*math.exp(math.log(299792458./5.)*e(k,72,126)))
def block(k):return (506-k)*3/60
class Camera:
    def __init__(self,scale):
        self.scale=scale
        ctx=self.ctx=gl.create_standalone_context(require=430)
        p=self.p=ctx.program(vertex_shader=shot.VERT,fragment_shader=shader())
        self.va=ctx.vertex_array(p,[])
        self.mat=ctx.texture((18,16),4,dtype='f4')
        self.buf=shot.bodies()
        size=(1920*scale,1080*scale)
        self.fbo=ctx.framebuffer([ctx.texture(size,4,dtype='f1'),ctx.texture(size,4,dtype='f4')])
        self.fbo.use();self.mat.use(0)
        p['uObjects'].value=0;p['uProperStages'].value=4;p['budget'].value=32768
        p['uStep'].value=.0015;p['uResolution'].value=size
        if scale==2:self.get=resolve(self)
    def frame(self,k):
        p=self.p;buf=self.buf
        A,B,ra,rb,a=layout(k)
        eye,f,r,fov=camera(k)
        for name,val in [('camera',eye),('forward',f),('rightDir',r),('upDir',np.cross(r,f)),('cA',A),('cB',B),('uParams',[2.,a,2*a/pi])]:p[name].value=tuple(val)
        p['uTanHalfFov'].value=tan(radians(fov/2))
        p['movingBlock'].value=k>=338
        p['blockZ'].value=block(k)
        p['halfEdge'].value=.91
        p['beta'].value=3./lightspeed(k)
        p['invC'].value=1./lightspeed(k)
        p['seconds'].value=max(0.,(k-338)/60)
        for i,(q,M) in enumerate([(A,ra),(B,rb)]):
            p[['Arot','Brot'][i]].write(M.T.astype('f4').tobytes())
            sign=1-2*i
            for col in range(2):
                j=8+i*2+col
                buf[j,0,1:]=q+M[:,0]*sign*(2*col-1)*(2.44+a)
                buf[j,2:5,1:]=M.T*np.array([[sign],[1.],[1.]])
            j=12+i
            buf[j,0,1:]=[0.,0.,-sign*(2.7+a)]
            buf[j,2:5,1:]=M.T
        buf[8:14,12,:3]=buf[8:14,2:5,1:]@[-.4,.85,.3]
        self.mat.write(buf.tobytes())
        fade=e(k,337,363)
        p['showCaps'].value=fade<1.
        self.va.render(vertices=3)
        if self.scale==2:
            rgb,stats=self.get(1920)
            if 0.<fade<1.:
                p['showCaps'].value=False
                self.va.render(vertices=3)
                bare,other=self.get(1920)
                rgb=cv2.addWeighted(rgb,1.-fade,bare,fade,0.)
                stats=np.maximum(stats,other)
            return rgb,stats
        im=np.frombuffer(self.fbo.read(components=3,alignment=1),np.uint8).reshape(1080,1920,3)[::-1]
        data=np.frombuffer(self.fbo.read(components=4,attachment=1,dtype='f4'),np.float32).reshape(1080,1920,4)
        return im,data.max(axis=(0,1))
def test(ks,name):
    cam=Camera(1)
    out=Image.new('RGB',(1440,270*((len(ks)+2)//3)))
    t=time.monotonic()
    for j,k in enumerate(ks):
        im,stats=cam.frame(k)
        print(k,round(time.monotonic()-t,3),stats,flush=True)
        img=Image.fromarray(im)
        img.save(work/f's{k}.jpg',quality=95,subsampling=0)
        out.paste(img.resize((480,270)),(j%3*480,j//3*270))
        out.save(work/(name+'.jpg'),quality=96,subsampling=0)
if __name__=='__main__':
    test([69,80,94,111,132,157,180,205,236,262,314,337,338,363,392,428,453,468,486,501,528,556,581,607],'test')
