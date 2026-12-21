from overlay import *
slide=798
zoom=884
pad=45
width=3.25
@lru_cache(1)
def colorbar():
 im=Image.new('RGBA',(520,112));p=ImageDraw.Draw(im)
 a=V([[.026,.098,.745],[.02,.63,1.],[.14,.91,.70],[1.,.88,.12],[1.,.055,.03]])
 arr=np.stack([np.interp(np.linspace(0,4,433),np.arange(5),x) for x in a.T],axis=1)
 p.rectangle((40,40,480,67),fill=(19,25,28,225))
 p.rectangle((42,42,478,65),fill=(255,255,255,245))
 im.paste(Image.fromarray(np.repeat(np.uint8(255*arr+.5)[None,:,:],20,axis=0)),(44,44))
 def add(txt,x,y):
    glyph=prev.ink(txt,False)
    im.alpha_composite(glyph,(x-glyph.width//2,y))
 add('von Mises 应力（kPa）',260,1)
 for x,t in zip([44,188,332,476],['0','1.5','3.0','4.5']):
    p.line((x,64,x,73),fill='black',width=6)
    p.line((x,64,x,73),fill='white',width=2)
    add(t,x,73)
 return im
def hud(im,k,a,c,border):
 x=round(border*1920)
 def put(pic):
    params(pic,k,a,c)
    paste(pic,colorbar(),(9,20),e(k,546,571))
 if x==0 or x==960:put(im)
 else:
    right=im.crop((x,0,1920,1080));pre=right.copy()
    put(right)
    im.paste(Image.blend(right,pre,e(x,5,240)),(x,0))
    left=Image.new('RGB',(960,1080))
    left.paste(im.crop((0,0,x,1080)),(960-x,0));put(left)
    im.paste(left,(x-960,0))
 if k>=slide:draw_divider(im,x,k-slide)
def clock(c,k):
 if c==0:
    return (k-1016)/380+(k-957)*e(k,896,1018)*(1/300-1/380)
 return (k-cuts[4+c]-pad-39)/300
def rig(c,k):
 t=clock(c,k)
 z=.73-3*t
 pos=V([[0,0,z],[-z,0,0],[math.sqrt(1.8**2-.44**2)-.44-2+3*t,0.,0.]])[c]
 if c==2:pos[0]*=-1
 top=edge+V([-.53,4.3,.02])+pos*V([.84,0,.76])
 if c==0:
    base=edge+pos
    u=e(k,slide,zoom)
    move=e(k,837,1110)
    r=mix(math.hypot(2.16,2.17),1.52,move)
    ang=mix(math.atan2(-2.16,2.17),-pi-.865,move)
    offset=V([r*sin(ang),mix(1.15,.74,move),r*cos(ang)])
    aim=base+mix(V([-.17,-.092,0.]),V([.04,-.045,0.]),max(move,u))
    eye=base+offset
    fov=56+32*u+11*move
 elif c==1:
    a=e(t,.07,.26)
    base=edge+V([10.3+z,0.,0.])
    eye=mix(edge+V([9.58,.77,-1.06]),base+V([-1.05,.77,-1.06]),a)
    aim=mix(edge+V([10.30,-.048,0.]),base+V([-.03,-.048,-.01]),a)
    fov=99
 else:
    base=edge+pos
    eye=base+V([-.99,.77,-1.13])
    aim=base+V([-.025,-.048,0.])
    fov=99
 return eye,aim,fov,top
def program(k):
 c=0 if k<1357 else 1 if k<1733 else 2
 a=.09;alpha=1.
 if k<slide:
    pose,a,c0,t=prepare(k)
    return pose,a,c0,t,1.,edge+V([0.,4.3,0.]),0.
 eye,aim,fov,top=rig(c,k)
 for b,n in [(1357,1),(1733,2)]:
    if b-pad-21<=k<=b+pad+21:
        alpha=1-e(k,b-pad-21,b-pad)+e(k,b+pad,b+pad+21)
    if b-pad<=k<=b+pad:
        u=e(k,b-pad,b+pad)
        # Extend the tracking velocity into and out of the pan.
        i0=k-(k-b+pad)*e(k,b-pad,b-10)
        i1=k+(b+pad-k)*(1-e(k,b+10,b+pad))
        E,P,F,H=rig(n-1,i0)
        G,Q,J,I=rig(n,i1)
        eye=mix(E,G,u)+V([0.,1.45,-3.25])*sin(pi*u)
        aim=mix(P,Q,u)
        top=mix(H,I,u)
        fov=mix(F,J,u)+8*sin(pi*u)
        alpha=0.
 return look(eye,aim,fov),a,c,clock(c,k),alpha,top,round(960*e(k,slide,zoom))/1920
def frame(k,cam):
 if k==0:return desktop(),[0.,0.,1.,1.]
 pose,a,c,t,alpha,top,border=program(k)
 if k<slide:
    cam.p['border'].value=0.
    if 202<=k<=381:
        if not hasattr(cam,'fixed'):cam.fixed=cam.render(pose,a,c,0.)
        rgb,st=cam.fixed
    else:rgb,st=cam.render(pose,a,c,t)
    if cam.scale==1:
        assert st[0]==0
        st=[st[1],st[2],st[3],st[3]]
 else:
    rgb,st=cam.view(pose,top,width,border,c if alpha>0 else -1,t)
    if 0<alpha<1:
        bare,ss=cam.view(pose,top,width,border,-1,t)
        rgb=cv2.addWeighted(rgb,alpha,bare,1-alpha,0)
        st=np.maximum(st,ss)
 im=Image.fromarray(rgb)
 hud(im,k,a,c,border)
 if k<62:
    x=round(1920*e(k,0,62))
    im.paste(im.crop((1920-x,0,1920,1080)),(0,0))
    im.paste(desktop(),(x,0));draw_divider(im,x,k,exit_frame=62)
 if 201<k<381:paste(im,dimension(),(0,0),e(k,202,224)*(1-e(k,352,381)))
 return im,st
def trial():
 cam=Scene(1)
 keys=[230,577,742,828,859,905,957,990,1016,1040,1085,1113,1160,1210,1285,1330,1357,1418,1467,1521,1561,1639,1680,1733,1796,1860,1915,1966,2038,2108]
 sheet=Image.new('RGB',(1440,270*10))
 for i,k in enumerate(keys):
    im,st=frame(k,cam)
    im.save(f's{k}.jpg',quality=94,subsampling=0)
    print(k,st,flush=True)
    sheet.paste(im.resize((480,270)),(i%3*480,i//3*270))
 sheet.save('test.jpg',quality=95)
def export(startIndex,stop):
 cam=Scene(2)
 now=time.time()
 for idx in range(startIndex,stop):
    a,b,_,name,v=edits[idx]
    if (w/name).exists():proof(w/name,b-a,(1920,1080));continue
    with encoder(w/name,b-a) as enc,open(w/f'log{idx}.csv','w') as log:
        for k in range(a-start,b-start):
            im,st=frame(k,cam)
            assert np.isfinite(st).all() and st[1]<.001 and st[2]>0
            print(k,*st,file=log,sep=',')
            enc.write(im.tobytes())
            if k%50==0:print(k,round(time.time()-now,1),flush=True)
if __name__=='__main__':
 if 'test' in sys.argv:trial()
 else:export(int(sys.argv[1]),int(sys.argv[2]))
