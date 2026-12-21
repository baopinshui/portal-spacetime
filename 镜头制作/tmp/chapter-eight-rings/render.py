from layout import *
import time
sys.path.insert(0,str(here/'lib'))
import moderngl as gl
import subprocess as sp
from functools import lru_cache
ff=recap.ff
project=recap.media.parent/'传送门.prproj'
old=recap.media/'第八节_历节动态分镜回顾与回推.mp4'
prior=recap.w/'大字标题_PR全段.mp4'
first=123478
last=124029
def save(im,name):
    cv2.imencode(Path(name).suffix,im,[cv2.IMWRITE_JPEG_QUALITY,94])[1].tofile(here/name)
def shader(kind):
    return (here/kind).read_text('utf8')
def atlas_tex(ctx):
    atlas=ctx.texture((16000,9000),3,dtype='f1')
    for i in range(20):
        f=np.fromfile(a.path(i),np.uint8).reshape(-1,45,80,3)
        if len(f)<2000: f=np.pad(f,[(0,2000-len(f)),(0,0),(0,0),(0,0)])
        im=np.ascontiguousarray(f.reshape(10,200,45,80,3).transpose(0,2,1,3,4))
        atlas.write(im,viewport=(0,i*450,16000,450))
    atlas.build_mipmaps(0,2)
    return atlas
class Render:
    def __init__(self,ss=2):
        self.ss=ss
        ctx=self.ctx=gl.create_standalone_context(require=330)
        print(ctx.info['GL_RENDERER'],flush=True)
        self.face=ctx.program(vertex_shader=shader('panel.vert'),fragment_shader=shader('panel.frag'))
        self.side=ctx.program(vertex_shader=shader('side.vert'),fragment_shader=shader('side.frag'))
        self.atlas=atlas_tex(ctx)
        self.sdf=ctx.texture_array((size,size,10),1,np.stack([o[0] for o in objects]).astype('f4'),dtype='f4')
        self.orig=ctx.texture((1920,1080),3,dtype='f1')
        self.orig.repeat_x=self.orig.repeat_y=False
        self.margin=ctx.texture((1920,1080),3,readone(123918),dtype='f1')
        self.margin.repeat_x=self.margin.repeat_y=False
        self.margin.build_mipmaps(0,2)
        self.face['margin']=5
        self.face['atlas']=0
        self.face['sdf']=1
        self.face['original']=2
        self.data=ctx.buffer(base)
        self.panels=ctx.vertex_array(self.face,[(self.data,'4f 4f 4f 4f /i','iBox','iInfo','iGlyph','iFx')])
        self.edges=[ctx.vertex_array(self.side,[(ctx.buffer(o[1]),'3f 2f','position','normal')]) for o in objects]
        self.avg=ctx.texture((1920,1080),3,dtype='f2')
        self.avg.repeat_x=self.avg.repeat_y=False
        self.temporal=ctx.framebuffer(self.avg)
        self.small=ctx.simple_framebuffer((1920,1080),components=3)
        fullscreen="""#version 330
        out vec2 uv;
        void main(){
            vec2 p=vec2(gl_VertexID%2,gl_VertexID/2);
            gl_Position=vec4(p*2.-1.,0.,1.);
            uv=p;
        }"""
        self.result=ctx.program(vertex_shader=fullscreen,fragment_shader="""#version 330
        uniform sampler2D scene;
        in vec2 uv;
        out vec4 frag;
        uniform float weight;
        void main(){frag=vec4(pow(texture(scene,uv).bgr,vec3(1.5))*weight,1.);}
        """)
        self.blit=ctx.vertex_array(self.result,[])
        self.finish=ctx.program(vertex_shader=fullscreen,fragment_shader=shader('finish.frag'))
        self.finish['avgImage']=4
        self.post=ctx.vertex_array(self.finish,[])
        self.hi=ctx.texture((1920*ss,1080*ss),3)
        self.hi.repeat_x=self.hi.repeat_y=False
        self.buffer=ctx.framebuffer(self.hi,ctx.depth_renderbuffer(self.hi.size))
        self.result['scene']=3
    def upload(self,im):
        self.orig.write(im)
        self.orig.build_mipmaps(0,2)
    def sample(self,k,n):
        ctx=self.ctx
        self.buffer.use()
        self.buffer.clear(.019,.027,.046)
        ctx.enable(gl.DEPTH_TEST)
        self.atlas.use(0)
        self.sdf.use(1)
        self.orig.use(2)
        self.margin.use(5)
        self.data.write(animate(k))
        stretch=scale(k)
        dimmer=.42-.14*ease(-15,7,k)+.72*ease(262,355,k)
        # Project the central Premiere frame and the extended grid with the same
        # camera, including the off-axis push into the next shot.
        from film import camera
        z,cx,cy=camera(self.current)
        rate=z*20.342
        self.face['cam']=((cx+2.545)/1.018,(cy-.509)/1.018,rate)
        self.face['zoom']=float(stretch*rate)
        self.face['now']=float(k+216)
        self.face['dimmer']=float(dimmer)
        self.face['intensity']=float(np.log(4/stretch)/np.log(4))
        self.face['emphasis']=float(ease(-18,26,k)*(1-ease(224,269,k)))
        self.panels.render(gl.TRIANGLE_STRIP,vertices=4,instances=N*N)
        for g in range(10):
            thick=depth(k,g)
            if thick<.002:continue
            self.side['thickness']=float(thick)
            self.side['center']=tuple(locate(k,g))
            self.side['glyph']=float(g)
            self.edges[g].render()
        self.temporal.use()
        ctx.disable(gl.DEPTH_TEST)
        ctx.enable(gl.BLEND)
        ctx.blend_func=gl.ONE,gl.ONE
        self.result['weight']=float(1/n)
        self.hi.use(3)
        self.blit.render(gl.TRIANGLE_STRIP,vertices=4)
        ctx.disable(gl.BLEND)
    def frame(self,f,im,quality=True):
        k=f-start
        if k<=-141 or k>=304:return im
        self.current=f
        self.upload(im)
        n=1
        if quality:
            if -7<=k<42 or 84<=k<125 or 217<=k<267:n=5
            elif -140<=k<-13 or 267<=k<304:n=3
        self.temporal.clear()
        for i in range(n):
            self.sample(k+.62*((i+.5)/n-.5),n)
        self.small.use()
        self.avg.build_mipmaps(0,6)
        self.avg.use(4)
        self.finish['gleam']=float(ease(-12,18,k)*(1-ease(236,261,k)))
        self.post.render(gl.TRIANGLE_STRIP,vertices=4)
        return np.frombuffer(self.small.read(components=3),np.uint8).reshape(1080,1920,3)
def readone(f,fn=old):
    return next(recap.decode(fn,f-recap.start,1,(1920,1080)))
def proof(times,ss=2):
    rd=Render(ss)
    for k in times:
        img=readone(start+k)
        out=rd.frame(start+k,img)
        save(out,f'test-{k}.jpg')
        save(cv2.resize(out,(864,486),interpolation=cv2.INTER_AREA),f'small-{k}.jpg')
if __name__=='__main__':
    proof([int(arg) for arg in sys.argv[1:]])
