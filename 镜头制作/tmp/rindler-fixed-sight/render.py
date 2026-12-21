from optics import *
import argparse,sys,subprocess,os,time
sys.path.insert(0,str(here.parent/'chapter-eight-rings/lib'))
import moderngl as gl
from PIL import Image, ImageFont, ImageDraw
from functools import lru_cache
W=1920; F=1080
bins=16384
scale=bins/math.sqrt(1.41)
slopes=((np.arange(bins)+.5)/scale)**2
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
vertex="""#version 430
void main(){
    vec2 p=vec2(gl_VertexID==1 ? 3.:-1., gl_VertexID==2 ? 3.:-1.);
    gl_Position=vec4(p,0.,1.);
}"""
class Lens:
    def program(self,name):
        return self.ctx.program(vertex_shader=vertex,fragment_shader=(here/name).read_text(encoding='utf8'))
    def emitters(self,name,res):
        tex=self.ctx.texture((res,res),4,dtype='f2')
        fbo=self.ctx.framebuffer([tex])
        fbo.use()
        p=self.program(name)
        p['size'].value=res
        self.ctx.vertex_array(p,[]).render(vertices=3)
        tex.build_mipmaps()
        tex.repeat_x=tex.repeat_y=False
        tex.filter=gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR
        fbo.release()
        return tex
    def __init__(self,ss=2):
        ctx=self.ctx=gl.create_standalone_context(require=430)
        print(ctx.info['GL_RENDERER'],flush=True)
        self.sky=self.emitters("sky.frag",3072)
        self.floor=self.emitters("floor.frag",3072)
        self.tex=ctx.texture((bins,4),4,dtype='f4')
        self.fbo=ctx.framebuffer([ctx.texture((W,F),3,dtype='f1')])
        p=self.shader=self.program("view.frag")
        p['binScale'].value=scale
        p['samples'].value=ss
        p['optical'].value=0
        p['skyTex'].value=1
        p['groundTex'].value=2
        self.triangle=ctx.vertex_array(p,[])
        self.start=[trace(0.,slopes,u) for u in [True,False]]
    def set_map(self,T):
        if T<=0.:
            ray=[s.copy() for s in self.start]
            for s in ray:s[:,1]+=T
        else:ray=[trace(T,slopes,u) for u in [True,False]]
        lut=np.stack([s[:,i:i+4] for s in ray for i in (0,4)]).astype('f4')
        self.tex.write(lut.tobytes())
        self.fbo.use()
        self.tex.use(0);self.sky.use(1);self.floor.use(2)
    def capture(self,both=True):
        self.shader["splitView"].value=int(both)
        self.shader["focus"].value=676. if both else 844.
        self.triangle.render(vertices=3)
        return self.fbo.read(components=3,alignment=1)

def stills(lens):
    for idx in (0,300,375,450,540,590,599):
        T=idx/FPS-5
        lens.set_map(T)
        for both in (True,False):
            im=Image.frombytes('RGB',(W,F),lens.capture(both))
            im.save(here/f'{"dual" if both else "up"}{idx}.jpg',quality=97,subsampling=0)
            im.resize((960,540),Image.Resampling.LANCZOS).save(here/f's{"d" if both else "u"}{idx}.jpg',quality=95)
        print(idx,flush=True)
if __name__=='__main__':
    stills(Lens(3))

