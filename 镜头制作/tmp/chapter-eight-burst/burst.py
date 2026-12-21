from motion import *
fsq="""#version 330
out vec2 uv;
void main(){
    uv=vec2(gl_VertexID%2,gl_VertexID/2);
    gl_Position=vec4(uv*2.-1.,0.,1.);
}"""
class Draw:
    def __init__(self,scale=2):
        self.br=Breakout()
        ctx=self.ctx=gl.create_standalone_context(require=330)
        print(ctx.info['GL_RENDERER'],flush=True)
        self.pg=ctx.program(vertex_shader=(here/'brick.vert').read_text('utf8'),fragment_shader=(here/'brick.frag').read_text('utf8'))
        self.data=ctx.buffer(reserve=self.br.packed.nbytes)
        self.geom=ctx.vertex_array(self.pg,[(ctx.buffer(mesh()),'3f 3f 3f','corner','cut','normal'),
            (self.data,'3f 3f 4f 3f 3f 3f 1f /i','centre','extent','rect','ex','ey','ez','flight')])
        self.pg['focal']=self.br.focal
        self.pg['wall']=0
        self.pg['plate']=1
        self.wall=ctx.texture(size,3)
        self.plate=ctx.texture(size,3,held())
        self.plate.repeat_x=self.plate.repeat_y=False
        self.hi=ctx.texture((1920*scale,1080*scale),3)
        self.canvas=ctx.framebuffer(self.hi,ctx.depth_renderbuffer(self.hi.size))
        self.acc=ctx.texture(size,3,dtype='f2')
        self.total=ctx.framebuffer(self.acc)
        self.result=ctx.simple_framebuffer(size,components=3)
        self.bg,self.back= self.shader('uniform float strength;','frag=vec4(texture(src,uv).bgr*strength,1.);',1)
        self.mix,self.sample=self.shader('uniform float weight;','frag=vec4(pow(texture(src,uv).rgb,vec3(1.60))*weight,1.);',2)
        self.end,self.post=self.shader('','frag=vec4(pow(texture(src,uv).bgr,vec3(1./1.60)),1.);',3)
    def shader(self,defs,expr,slot):
        p=self.ctx.program(vertex_shader=fsq,fragment_shader='#version 330\nuniform sampler2D src;\nin vec2 uv;out vec4 frag;\n'+defs+'\nvoid main(){'+expr+'}')
        p['src']=slot
        return p,self.ctx.vertex_array(p,[])
    def frame(self,k,im,quality=1,shutter=.46):
        ctx=self.ctx
        self.wall.write(im)
        self.wall.build_mipmaps(0,4)
        self.wall.use(0)
        self.plate.use(1)
        ns=1 if k<impact else (7 if k<25 else 11 if k<37 else 19)
        ns=max(1,int(ns*quality))
        self.mix['weight']=1./ns
        self.total.clear()
        for i in range(ns):
            sampletime=k+((i+.5)/ns-.5)*shutter
            self.canvas.use()
            self.canvas.clear()
            self.bg['strength']=.12+.88*smooth(impact-.5,impact+7,sampletime)
            self.back.render(gl.TRIANGLE_STRIP,vertices=4)
            ctx.enable(gl.DEPTH_TEST)
            self.data.write(self.br.state(sampletime))
            self.pg['lip']=1.35*smooth(impact-4,impact+3,sampletime)
            self.geom.render(instances=400)
            ctx.disable(gl.DEPTH_TEST)
            self.total.use()
            self.hi.use(2)
            ctx.enable(gl.BLEND)
            ctx.blend_func=gl.ONE,gl.ONE
            self.sample.render(gl.TRIANGLE_STRIP,vertices=4)
            ctx.disable(gl.BLEND)
        self.result.use()
        self.acc.use(3)
        self.post.render(gl.TRIANGLE_STRIP,vertices=4)
        return np.frombuffer(self.result.read(components=3),np.uint8).reshape(1080,1920,3)
def runTest():
    rd=Draw()
    examples=[8,13,16,19,22,25,28,31,34,37,40,43,46,49,52]
    pics=[]
    for k in examples:
        p=wallFrame(still(anchor+k-edit.start),k)
        q=rd.frame(k,p,.6)
        save('b%d.jpg'%k,q,960)
        pics.append(cv2.resize(q,(448,252),interpolation=cv2.INTER_AREA))
    save('burst.jpg',np.vstack([np.hstack(pics[i:i+3]) for i in range(0,len(pics),3)]))
    layer=still(58,edit.media/edit.chapter,True)
    b=held().copy()
    edit.overlay(b,layer,linear=True)
    save('title.jpg',b,1104)
if __name__=='__main__':runTest()
