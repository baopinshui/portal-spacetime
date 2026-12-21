from recap import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from contextlib import contextmanager, nullcontext
from archive import Archive,origin as archive_origin,length as archive_length,stride as archive_stride

F=(1920,1080)
def ease(a,b,k):
    u=min(1,max(0,(k-a)/(b-a)))
    return u*u*u*(10+u*(-15+u*6))

bg='第八节_历节动态分镜回顾与回推.mp4'
core='第八节_核心结论_第五节完整度规.mov'
punct='第八节_问号变为感叹号.mov'
chapter='第八节_胡闹广相闪变传送门_大字落印.mov'
edits=[(start,end,bg,0),(metric,question+23,core,1),
       (question,title,punct,2),(title+11,speech-52,chapter,1)]

@contextmanager
def encoder(name,alpha):
    dest=w/name
    codec=(['-c:v','qtrle','-pix_fmt','argb'] if alpha else
           ['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1',
            '-c:v','libx264','-preset','fast','-crf','14','-pix_fmt','yuv420p',
            '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709'])
    with sp.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','bgra' if alpha else 'bgr24',
                   '-s','1920x1080','-r','60','-i','pipe:0','-an','-filter_threads','2',
                   *codec,'-threads','4','-movflags','+faststart',dest],stdin=sp.PIPE) as p:
        try:yield p.stdin
        finally:p.stdin.close()
        if p.wait():raise RuntimeError(name)

def mapped(key,size,n):
    return np.memmap(w/'cache'/(str(key)+'.raw'),np.uint8,'r',shape=(n,size[1],size[0],3))

def camera(f):
    departure=ease(start,start+259,f)
    arrival=ease(speech-53,end-1,f)
    far=1/(20*1.018-.018)
    z=np.exp(np.log(far)*departure*(1-arrival))
    distance=(1/z-1)/(1/far-1)
    if arrival>0:
        return z,1.018*(-6+3.5*distance),1.018*(3-2.5*distance)
    return z,-2.5*1.018*distance,.5*1.018*distance

def base(proof=None):
    low={key:mapped(key,S,(count+1)//2) for key in layout}
    near={key:mapped(str(key)+'-near',(896,504),89) for (x,y),key in slots.items()
          if isinstance(key,int) and abs(x)<=1 and abs(y)<=1}
    home=mapped('home-near',F,178)
    target=mapped('next-near',F,178)
    bank=Archive()
    inner=dict(slots);del inner[-2,1];inner[-6,3]='next'
    far=[(x,y) for y in range(-9,11) for x in range(-12,8) if (x,y) not in inner]
    # Interleave the chapters across the wall while retaining a unique source
    # time in every cell. Neighbouring panels do not show the same camera cut.
    rng=np.random.default_rng(831)
    times=np.linspace(archive_origin+32,archive_origin+archive_length*archive_stride-count-32,len(far),dtype=int)
    used={key for key in layout if isinstance(key,int)}
    for i,t in enumerate(times):
        while min(abs(int(t)-s) for s in used)<12:t+=15
        used.add(int(t));times[i]=t
    outer=dict(zip(far,rng.permutation(times).tolist()))
    domain=[((gx,gy),inner.get((gx,gy)),outer.get((gx,gy))) for gy in range(-9,11) for gx in range(-12,8)]
    assert len(domain)==400 and len(set(outer.values()))==375
    with (encoder(bg,False) if proof is None else nullcontext(None)) as out:
        for k in (range(count) if proof is None else (proof,)):
            f=k+start
            z,cx,cy=camera(f);ww=1920*z;hh=1080*z
            im=np.empty((1080,1920,3),np.uint8);im[:]=(22,20,18)
            for (gx,gy),key,source in domain:
                left=960+ww*(1.018*gx-cx-.5);top=540+hh*(1.018*gy-cy-.5)
                right=left+ww;bottom=top+hh
                x0=max(0,round(left));x1=min(1920,round(right))
                y0=max(0,round(top));y1=min(1080,round(bottom))
                if x0>=x1 or y0>=y1:continue
                frame=low[key][k//2] if key is not None else bank.frame(source,k)
                if k<178:
                    if key=='home':frame=home[k]
                    elif key in near:frame=near[key][k//2]
                if key=='next' and k>=count-178:frame=target[k-count+178]
                sw,sh=round(right)-round(left),round(bottom)-round(top)
                tile=cv2.resize(frame,(sw,sh),interpolation=cv2.INTER_AREA if ww<frame.shape[1] else cv2.INTER_LINEAR)
                dx=x0-round(left);dy=y0-round(top)
                im[y0:y1,x0:x1]=tile[dy:dy+y1-y0,dx:dx+x1-x0]
            # Luminance only: all small screens stay in focus.
            shade=(.46*ease(metric-16,metric+10,f)+.12*ease(question-8,question+20,f)+
                   .14*ease(title-4,title+18,f))*(1-ease(speech-57,end-22,f))
            if shade:im=cv2.convertScaleAbs(im,alpha=1-shade)
            if proof is None:out.write(im.data)
            else:return im

def formula(f,bank):
    enter=ease(metric,metric+14,f);out=ease(question,question+22,f)
    scale=(.81+.025*enter)*(1-.42*out)
    ww=round(1920*scale);hh=round(1080*scale)
    x=(1920-ww)//2;y=round(492-hh/2+44*out)
    layer=np.zeros((1080,1920,4),np.uint8)
    layer[y:y+hh,x:x+ww,:3]=cv2.resize(bank[f-metric],(ww,hh),interpolation=cv2.INTER_AREA)
    layer[y:y+hh,x:x+ww,3]=round(255*enter*(1-out));return layer

@lru_cache(None)
def outlines():
    # The same face, em size and dark stroke as chapter six's portal question.
    scale=2;font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',438*scale)
    def glyph(char):
        canvas=Image.new('L',(680,800));d=ImageDraw.Draw(canvas)
        l,t,r,b=font.getbbox(char)
        d.text(((680-r+l)//2-l,(800-b+t)//2-t),char,fill=255,font=font)
        contours=cv2.findContours(np.uint8(np.asarray(canvas)>127),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]
        assert len(contours)==2
        result=[]
        for contour in sorted(contours,key=lambda c:cv2.boundingRect(c)[1]):
            p=contour[:,0].astype(float);p=np.vstack((p,p[:1]))
            arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
            ts=np.linspace(0,arc[-1],512,endpoint=False)
            result.append(np.stack([np.interp(ts,arc,p[:,j]) for j in (0,1)],axis=1))
        return result
    qa,ex=glyph('?'),glyph('!')
    pairs=[]
    for a,b in zip(qa,ex):
        idx=min(range(len(b)),key=lambda i:np.square(a-np.roll(b,i,axis=0)).sum())
        pairs.append((a,np.roll(b,idx,axis=0)))
    return pairs

def punctuation(f):
    morph=ease(question+125,question+151,f)
    contours=[np.rint(a*(1-morph)+b*morph).astype(np.int32) for a,b in outlines()]
    mask=np.zeros((800,680),np.uint8);cv2.fillPoly(mask,contours,255,cv2.LINE_AA)
    thick=cv2.dilate(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(35,35)))
    mask=cv2.resize(mask,(340,400),interpolation=cv2.INTER_AREA)
    thick=cv2.resize(thick,(340,400),interpolation=cv2.INTER_AREA)
    val=ease(question+2,question+22,f)*(1-ease(title-14,title-1,f))
    im=np.zeros((1080,1920,4),np.uint8);part=im[306:706,790:1130]
    m=mask.astype(np.float32)/255
    for i,base_col in enumerate((41,32,24)):part[:,:,i]=np.rint(base_col+(255-base_col)*m)
    part[:,:,3]=np.rint(thick*val)
    return im

def text_layer(mask,x,y,opacity):
    # A small soft edge follows the ink, keeping the gaps between letters clear.
    art=Image.new('RGBA',(mask.width+16,mask.height+18))
    shadow=Image.new('RGBA',art.size,(4,9,13))
    a=Image.new('L',art.size);a.paste(mask,(8,10));shadow.putalpha(a.filter(ImageFilter.GaussianBlur(3.2)))
    ink=Image.new('RGBA',art.size,(250,249,243))
    a=Image.new('L',art.size);a.paste(mask,(8,6));ink.putalpha(a);shadow.alpha_composite(ink)
    layer=np.zeros((1080,1920,4),np.uint8)
    rgba=cv2.cvtColor(np.asarray(shadow),cv2.COLOR_RGBA2BGRA)
    rgba[:,:,3]=np.rint(rgba[:,:,3]*opacity).astype(np.uint8)
    layer[y-6:y-6+art.height,x-8:x-8+art.width]=rgba
    return layer

def make_title(suffix):
    # Ink centres measured on the two boxes in the supplied program monitor.
    x0,y0=360,180
    im=Image.new('L',(1250*2,690*2));d=ImageDraw.Draw(im)
    section=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',350)
    main=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',452)
    for face,full,txt,cy in [(section,'第八节','第八节',304),(main,'胡闹传送门','胡闹'+suffix,671)]:
        l,t,r,b=face.getbbox(full)
        pos=(round((989-x0)*2-(l+r)/2), round((cy-y0)*2-(t+b)/2))
        d.text(pos,txt,font=face,fill=255)
    return text_layer(im.resize((1250,690),Image.Resampling.LANCZOS),x0,y0,1)

def stamp_entry(layer,age):
    # Same five-frame exponential zoom and 0.76-frame shutter as the SOLVED stamp.
    center=(989.,505.)
    if age<5:
        src=layer.astype(np.float32)/255
        src[:,:,:3]*=src[:,:,3:4]
        total=np.zeros_like(src)
        for i in range(11):
            t=age+((i+.5)/11-.5)*.76
            if t<0:continue
            transform=cv2.getRotationMatrix2D(center,0,8**(1-t/5))
            total+=cv2.warpAffine(src,transform,F)*(ease(0,.75,t)/11)
        alpha=total[:,:,3:4]
        np.divide(total[:,:,:3],alpha,out=total[:,:,:3],where=alpha>1e-7)
        return np.uint8(np.clip(total*255+.5,0,255))
    t=age-5
    if 0<t<25:
        dx=6*np.exp(-t/4.8)*np.sin(1.27*t)
        dy=22*np.exp(-t/5)*np.sin(1.04*t)
        return cv2.warpAffine(layer,np.float32([[1,0,round(dx)],[0,1,round(dy)]]),F)
    return layer

def titles(f,choices):
    k=f-title
    switches={108:'',110:'广相',113:'',115:'传送门',117:'广相',119:'',121:'传送门'}
    word='广相'
    for tick,value in switches.items():
        if k>=tick:word=value
    out=1-ease(speech-76,speech-53,f)
    art=stamp_entry(choices[word],f-title-11)
    if out==1:return art
    art=art.copy();art[:,:,3]=np.rint(art[:,:,3]*out)
    return art

def title_movie():
    choices={s:make_title(s) for s in ('广相','','传送门')}
    a,b,name,_=edits[-1]
    with encoder(name,True) as sink:
        for f in range(a,b):sink.write(titles(f,choices).data)

def foreground():
    bank=mapped('core',(1600,900),348)
    choices={s:make_title(s) for s in ('广相','','传送门')}
    for a,b,name,v in edits[1:]:
        with encoder(name,True) as out:
            for f in range(a,b):
                im=formula(f,bank) if name==core else punctuation(f) if name==punct else titles(f,choices)
                out.write(im.data)

if __name__=='__main__':
    if 'background' in sys.argv:base()
    if 'foreground' in sys.argv:foreground()
    if 'title' in sys.argv:title_movie()
