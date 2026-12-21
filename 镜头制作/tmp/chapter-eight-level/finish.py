from pathlib import Path
import os,sys,json,subprocess as sp
import cv2 as cv,numpy as np
from PIL import Image
from functools import lru_cache
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'film-parameter-overlay'))
from make import line_image,ff
probe=ff.with_name('ffprobe.exe')
root=here.parents[1]
media=root/'剪辑/视频'

from make import orange
title='第八节_顺时针两圈飞出环室_不等大双门_三点六倍外景平视冲刺'
pic=media/(title+'.mp4')
overlay=media/'逐帧无损'/(title+'_场景参数.mov')
preview=root/'视频输出'/(title+'_PR预览.mp4')
start=134317
N=725
lead=60
hand=121
index=json.loads((here/'resolve.json').read_text())
def ease(k,a,b):
    t=max(0.,min(1.,(k-a)/(b-a)))
    return t**3*(10+t*(-15+6*t))
def rgba(s,y,im,col=(255,255,255),opacity=1):
    if opacity<=0:return
    art=line_image(s,col)
    if opacity<1:
        art=art.copy()
        art.putalpha(art.getchannel('A').point(lambda a:round(a*opacity)))
    im.alpha_composite(art,(13,165+y))
@lru_cache(20)
def layer(k):
    k=min(k,149)
    im=Image.new('RGBA',(1920,620))
    for y,s in enumerate(['光速：299792458 m/s','相机四速：视作静态观者','频移：开','光路：零测地线']):
        rgba(s,32*y,im)
    old=1-ease(k,114,121)
    if old>0:
        f=1-ease(k,15,37)
        rgba('房间：R=9 m  H=8 m',136,im,opacity=old)
        rgba('中心柱：R=1 m',168,im,opacity=old)
        rgba('Weyl 场：自由涡',208,im,opacity=f)
        rgba('随身尺度：×1.000',208+round(32*f),im,opacity=old)
    if k>=hand:
        alpha=ease(k,hand-1,hand+7)
        color=tuple(round(x+(255-x)*ease(k,hand+12,hand+26)) for x in orange)
        for i,txt in enumerate(['门对：R=2 m','a=0.09 m  h≈0.0573 m','B 门尺度：×0.5（R=1 m）']):
            rgba(txt,136+32*i,im,color,alpha)
        rgba('随身尺度：×1.000',240,im,opacity=alpha)
    return im
def read(d,k):
    p=here/d/f'{k:03d}.png'
    assert p.exists(),p
    return cv.imread(str(p))
@lru_cache(3)
def frame(k):
    assert k>=101
    if k<hand:return read('room',k)
    ims=[read('beyond',j) for j in index[str(k)]]
    if len(ims)==1:return ims[0]
    return cv.convertScaleAbs(np.sum(ims,axis=0,dtype=np.uint16),alpha=1/len(ims))
def base(k):
    return frame(min(k,130))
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

oldTitle=title.replace('三点六倍外景平视冲刺','桌沿内侧双倍外景')
original=media/(oldTitle+'.mp4')
def same_labels():
    import shutil
    source=overlay.with_name(oldTitle+'_场景参数.mov')
    assert not overlay.exists()
    verify(source,N,True)
    shutil.copyfile(source,overlay)
def picture():
    assert not pic.exists()
    tmp=here/'picture.mp4'
    # Pass the previous, unchanged camera move through as YUV. Convert only
    # the incoming RGB frames. Hold the static end view through both captions.
    e=encode(N,8)
    graph=('[0:v]trim=end_frame=101,setpts=PTS-STARTPTS,setsar=1[room];'
           '[1:v]'+e[1]+',tpad=stop_mode=clone:stop=594[outside];'
           '[room][outside]concat=n=2:v=1:a=0,fps=60[out]')
    args=[ff,'-v','error','-xerror','-y','-i',original,'-f','rawvideo','-pix_fmt','bgr24',
          '-s','1920x1080','-framerate','60','-i','pipe:0','-filter_complex',graph,'-map','[out]']+e[2:]
    pipe(args+[tmp],(memoryview(base(k)) for k in range(101,131)))
    verify(tmp,N)
    tmp.rename(pic)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        if arg=='pic':picture()
        elif arg=='labels':same_labels()
        else:sample(int(arg))
