from typebody import *
def word(k):
    if k<108:return '广相'
    for start,w in [(121,'传送门'),(119,''),(117,'广相'),(115,'传送门'),(113,''),(110,'广相'),(108,'')]:
        if k>=start:return w
class Track:
    def __init__(self):
        self.focal=focal
        self.track=np.fromfile(root/'track.bin',np.float32).reshape(-1,400,7)
        self.info=json.loads((root/'impact.json').read_text('utf8'))
        self.hit=np.array([999 if t is None else t for t in self.info['first']])
        self.last=int(np.ceil(self.info['last']))+1
        self.packed=np.zeros((400,20),np.float32)
        self.packed[:,3:5]=(grid()[:,2:]-grid()[:,:2])*.5
        self.packed[:,5]=21.
        self.packed[:,6:10]=grid()
    def state(self,k):
        x=max(0,(k-active)*steps)
        i=int(x)
        t=x-i
        a,b=self.track[i],self.track[i+1]
        q=a[:,3:]*(1.-t)+np.where((a[:,3:]*b[:,3:]).sum(1)[:,None]<0.,-t,t)*b[:,3:]
        self.packed[:,:3]=a[:,:3]*(1.-t)+b[:,:3]*t
        self.packed[:,10:19]=Rotation.from_quat(q).as_matrix().transpose(0,2,1).reshape(400,9)
        self.packed[:,19]=np.clip((k-np.minimum(self.hit,15))/6.,0,1)
        return self.packed
def shader(path):
    return (root/path).read_text('utf8').replace('#include camera',(root/'camera.glsl').read_text('utf8')).replace('#include shadow',(root/'shadow.glsl').read_text('utf8'))
class World(Draw):
    def __init__(self,scale=2):
        super().__init__(scale)
        self.br=Track()
        ctx=self.ctx
        self.pg=ctx.program(vertex_shader=shader('brick.vert'),fragment_shader=shader('brick.frag'))
        self.geom=ctx.vertex_array(self.pg,[(ctx.buffer(mesh()),'3f 3f 3f','corner','cut','normal'),
            (self.data,'3f 3f 4f 3f 3f 3f 1f /i','centre','extent','rect','ex','ey','ez','flight')])
        self.pg['wall']=0
        self.pg['plate']=1
        self.letter=ctx.program(vertex_shader=shader('letter.vert'),fragment_shader=shader('letter.frag'))
        self.sm=ctx.depth_texture((2560,1920))
        self.shadow=ctx.framebuffer(depth_attachment=self.sm)
        self.blank=ctx.depth_texture((1,1))
        self.sm.compare_func='<='
        self.sm.repeat_x=self.sm.repeat_y=False
        self.setcamera(False)
        self.letter['scale']=textScale
        self.letter['sdf']=4
        self.glyph={}
        for name in ('广相','','传送门'):
            _,vertices,mask=ink(name)
            geom=ctx.vertex_array(self.letter,[(ctx.buffer(vertices),'3f 3f','p','n')])
            dist=cv2.distanceTransform(mask,cv2.DIST_L2,5)-cv2.distanceTransform(1-mask,cv2.DIST_L2,5)
            tex=ctx.texture(size,1,dist.astype('f4'),dtype='f4')
            self.glyph[name]=(geom,tex)
    def setcamera(self,side,k=0):
        self.side=side
        if side:
            move=smooth(8.,64.,k)
            a,h=np.radians([74.+13.5*smooth(-10.,9.,k)-44.5*move,5.+7.*move])
            c,b=np.cos(a),np.sin(a)
            ch,sh=np.cos(h),np.sin(h)
            m=np.array([[c,0,-b],[sh*b,ch,sh*c],[ch*b,-sh,ch*c]])
            eye=m[2]*3750+[-60.,10.,-185.+625.*move]
            focus=2290.+620.*smooth(-5.,14.,k)-620.*smooth(17.,38.,k)
        else:m,eye,focus=np.eye(3),[0.,0.,focal],focal
        for p in (self.letter,self.pg):
            p['eye']=tuple(eye)
            p['view'].write(m.T.astype('f4').tobytes())
            p['focal']=focus
            p['depthLight']=5
    def stamp(self,k):
        r=pose(k)
        self.letter['pose']=tuple(r[:3])
        self.letter['orient'].write(Rotation.from_quat(r[3:]).as_matrix().T.astype('f4').tobytes())
        geom,tex=self.glyph[word(k)]
        tex.use(4)
        geom.render()
    def draw(self,k,im=None,ns=1,shutter=.45):
        ctx=self.ctx
        flying=self.side or k<self.br.last
        if flying:
            self.wall.write(im)
            self.wall.build_mipmaps(0,4)
            self.wall.use(0)
        self.plate.use(1)
        self.mix['weight']=1./ns
        self.total.clear()
        for i in range(ns):
            time=k+((i+.5)/ns-.5)*shutter
            if flying:
                self.data.write(self.br.state(time))
                self.pg['lip']=1.35*smooth(6,13,time)
            for light in (1,0):
                self.letter['pass']=light
                self.pg['pass']=light
                if light:
                    self.blank.use(5)
                    self.shadow.use()
                    self.shadow.clear()
                else:
                    self.sm.use(5)
                    self.canvas.use()
                    self.canvas.clear(.098,.130,.177)
                    if not self.side:
                        self.bg['strength']=.11+.89*smooth(9.,14.,time)
                        self.back.render(gl.TRIANGLE_STRIP,vertices=4)
                ctx.enable(gl.DEPTH_TEST)
                self.stamp(time)
                if flying:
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
def proofs():
    rd=World()
    times=[8,11,13,15,17,19,21,23,25,27,29,31,34,38,41,45,50,55,60,70,160]
    items=[]
    for k,im in enumerate(edit.decode(base,anchor+8-edit.start,64,size),8):
        if k not in times:continue
        pic=rd.draw(k,wallFrame(im,k),ns=10)
        save(root/f'frame{k}.jpg',pic,1024)
        items.append(cv2.resize(pic,(432,243),interpolation=cv2.INTER_AREA))
    last=rd.draw(160)
    items.append(cv2.resize(last,(432,243),interpolation=cv2.INTER_AREA))
    save(root/'last.jpg',last,1152)
    save(root/'sheet.jpg',np.vstack([np.hstack(items[i:i+3]) for i in range(0,len(items),3)]))
if __name__=='__main__':proofs()
