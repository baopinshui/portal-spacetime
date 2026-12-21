from pathlib import Path
import os,sys,json,subprocess as sp
import cv2 as cv,numpy as np
from PIL import Image
from functools import lru_cache
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'chapter-eight-vortex'))
import film as style
from film import ease,glyph,width,mix,white
style.root=here/'type'
style.layout=json.loads((style.root/'layout.json').read_text('utf8'))
style.glyph.cache_clear()
sys.path.insert(0,str(here.parent/'film-parameter-overlay'))
from make import line_image,ff
probe=ff.with_name('ffprobe.exe')
root=here.parents[1]
media=root/'剪辑/视频'
title='第八节_不等大双门与Weyl联络平直'
pic=media/(title+'.mp4')
overlay=media/'逐帧无损'/(title+'_曲率公式与场景参数.mov')
preview=root/'视频输出'/(title+'_PR预览.mp4')
start=133353
N=964
lead=60
def visibility(k):return ease(k,215,257)*(1-ease(k,921,963))
def pulse(k,begin,end):
    return ease(k,begin,begin+16)*(1-ease(k,end-22,end))*(1-.68*ease(k,begin+24,begin+39)*(1-ease(k,begin+40,begin+56)))
def grid(k):return pulse(k,404,579)
def face(k):return pulse(k,791,932)
def blend(x,y,t):
    if t<=0:return x
    if t>=1:return y
    return cv.addWeighted(x,1-t,y,t,0.)
@lru_cache(7)
def load(k,paper=False):
    path=here/('paper' if paper else 'full')/f'{k:03d}.png'
    assert path.exists(),path
    return cv.imread(str(path))
def image(k):
    if k<16:return load(k,True)
    if k<74:return blend(load(k,True),load(k+1000),ease(k,16,74))
    if k<78:return load(k+1000)
    if k<154:return blend(load(k+1000),load(k),ease(k,77,154))
    if k<394:return load(k)
    t=grid(k)
    if t>0:return blend(load(394),load(2394),t)
    return blend(load(394),load(3394),face(k))
def base(k):
    img=image(k).copy()
    strength=visibility(k)
    if strength<=0:return img
    top=292
    view=img[:top]
    small=cv.resize(view,(480,73),interpolation=cv.INTER_AREA)
    soft=cv.resize(cv.GaussianBlur(small,(23,23),3.8),(1920,top),interpolation=cv.INTER_CUBIC)
    for j in range(top):
        alpha=(1-ease(j,196,top))*strength
        cv.addWeighted(view[j],1.-alpha,soft[j],.49*alpha,0.,dst=view[j])
    return img
panel=Image.new('RGBA',(320,295))
for y,t in [(0,'光速：299792458 m/s'),(32,'相机四速：视作静态观者'),(64,'频移：开'),(96,'光路：零测地线'),(136,'房间：R=9 m  H=8 m'),(168,'中心柱：R=1 m'),(208,'Weyl 场：自由涡'),(240,'随身尺度：×1.000')]:
    panel.alpha_composite(line_image(t,(255,255,255)),(0,y))
@lru_cache(12)
def letter(key,n,color):
    w,h,a,b=glyph(key,n)
    alpha=a+b
    rgb=(a[:,:,None]*np.float32(color)+b[:,:,None]*np.float32(style.ink))/np.where(alpha>0,alpha,1)[:,:,None]
    return Image.fromarray(np.rint(np.dstack((rgb,alpha*255))).astype('uint8')),h
def layer(k):
    im=Image.new('RGBA',(1920,620))
    im.paste(panel,(13,round(165+131*visibility(k))))
    def add(key,x,y,opacity,color=white):
        if opacity<=0:return
        art,h=letter(key,n,color)
        if opacity<1:
            art=art.copy()
            art.putalpha(art.getchannel('A').point(lambda a:round(a*opacity)))
        im.alpha_composite(art,(round(x)-14,round(y)-h-14))
    n=65
    hide=1-ease(k,918,953)
    add('connection',960-width('connection',n)/2,88,ease(k,239,275)*hide)
    u=ease(k,414,449)*(1-ease(k,570,601)+ease(k,793,828))
    x=960-(width('curvature',n)+u*(width('zero',n)+13))/2
    add('curvature',x,187,ease(k,307,350)*hide)
    hot=mix((255,202,115),(112,253,189),ease(k,577,603))
    add('zero',x+width('curvature',n)+13,187,ease(k,427,453)*hide*(1-ease(k,567,585)+ease(k,810,838)),hot)
    return im
def sample(k):
    x=Image.fromarray(base(k)[:,:,::-1])
    a=layer(k);x.paste(a,(0,0),a)
    x.save(f'sample{k}.png')

def verify(path,n,labels=False):
    stream,=json.loads(sp.check_output([probe,'-v','error','-of','json','-show_streams','-count_frames',path]))['streams']
    desc=[stream[k] for k in ('width','height','avg_frame_rate','nb_read_frames','codec_name','pix_fmt','start_time')]
    print(path.name,desc,flush=True)
    assert desc==[1920,1080,'60/1',str(n),'qtrle' if labels else 'h264','argb' if labels else 'yuv420p','0.000000']
    if not labels: assert stream['color_space']=='bt709'
    else:
        flags=json.loads(sp.check_output([probe,'-v','error','-select_streams','v:0','-show_entries','packet=flags','-of','json',path]))['packets']
        assert len(flags)==n and all('K' in x['flags'] for x in flags),path


def pipe(args,src):
    with sp.Popen(args,stdin=sp.PIPE) as proc:
        try:
            for data in src:proc.stdin.write(data)
        finally:proc.stdin.close()
        assert proc.wait()==0


def encode(n,crf=11):
    return ['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p',
            '-frames:v',str(n),'-an','-c:v','libx264','-crf',str(crf),'-preset','fast','-threads','6','-g','60',
            '-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']

def mediafile(labels):
    path=overlay if labels else pic
    tmp=here/('upper.mov' if labels else 'picture.mp4')
    args=[ff,'-v','error','-xerror','-y','-f','rawvideo','-pix_fmt','rgba' if labels else 'bgr24','-s','1920x620' if labels else '1920x1080','-framerate','60','-i','pipe:0']
    if labels:
        args+=['-an','-vf','format=argb,pad=1920:1080:0:0:color=black@0,setsar=1','-c:v','qtrle','-g','1','-pix_fmt','argb','-threads','1','-video_track_timescale','60000','-movflags','+faststart']
    else:args+=encode(N,11)
    def stream():
        for k in range(N):
            if k%180==0:print(k,flush=True)
            yield layer(k).tobytes() if labels else memoryview(base(k))
    assert not path.exists()
    pipe(args+[tmp],stream())
    verify(tmp,N,labels)
    tmp.rename(path)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg in ('pic','labels'):mediafile(arg=='labels')
        else:sample(int(arg))

