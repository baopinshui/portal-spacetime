from pathlib import Path
import os,sys,json,subprocess as sp
from functools import lru_cache
import numpy as np
import cv2 as cv
from PIL import Image,ImageFilter,ImageFont,ImageDraw
w=Path(__file__).resolve().parent
root=w.parents[1]
os.chdir(w)
cv.setNumThreads(4)
previous=w.parent/'chapter-eight-zero-pair'
prev,nxt,_=json.loads((previous/'plan.json').read_text('utf8'))
assert prev[:2]==[141067,141132] and nxt[0]==141132
N=480
W,H=1440,810
left,top=240,114
frame=3
first=596  # Both ends fall on the matching held drawings of the 10:57 and 11:05 screenshots.
name='第八节_optozorax口袋空间'
tools=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe')).parent
ff,probe=tools/'ffmpeg.exe',tools/'ffprobe.exe'
args=[ff,'-v','error','-xerror','-nostdin']
media=root/'剪辑/视频'
master=Image.open(previous/'frames/master/0064.png').convert('RGB')
plan=[141132,141612,(media/(name+'_接缝定格虚化.mp4')).as_posix(),(media/'逐帧无损'/(name+'_原片小窗与场景参数.mov')).as_posix()]
(w/'plan.json').write_text(json.dumps([plan],ensure_ascii=False),'utf8')
def ease(k,x,y):
    t=max(0,min(1,(k-x)/(y-x)))
    return t*t*t*(10+t*(-15+6*t))
def hud(k):return 1-ease(min(k,N-1-k),0,10)
def blur(k):return ease(min(k,N-1-k),0,35)
def pop(k):return ease(min(k,N-1-k),10,35)
class Movie:
    def __init__(self):
        self.cap=cv.VideoCapture('excerpt.mkv')
        assert self.cap.get(cv.CAP_PROP_FPS)==60 and self.cap.get(cv.CAP_PROP_FRAME_COUNT)>=first+N
        self.index=-1
    def get(self,k):
        if k!=self.index+1 or k==0:self.cap.set(1,first+k)
        ok,im=self.cap.read()
        assert ok and im.shape==(718,1276,3)
        self.index=k
        return cv.cvtColor(cv.resize(im[3:714,6:1270],(W,H),interpolation=cv.INTER_LANCZOS4),cv.COLOR_BGR2RGB)
movie=Movie()
def read_frame(path,k,rgb=True):
    argv=args+['-threads','2','-ss',str(k/60),'-i',path,'-frames:v','1']
    if rgb:argv+=['-vf','scale=in_color_matrix=bt709:out_range=pc']
    data=sp.check_output(argv+['-f','rawvideo','-pix_fmt','rgb24' if rgb else 'rgba','-'])
    return np.frombuffer(data,np.uint8).reshape(1080,1920,3 if rgb else 4)
@lru_cache(None)
def params():return read_frame(prev[3],64,False)
@lru_cache(2)
def blurred(a):
    if a==0:return np.asarray(master)
    return np.array(Image.blend(master.filter(ImageFilter.GaussianBlur(a*20)),Image.new('RGB',master.size),.27*a))
def bg(k):return blurred(blur(k))
def fg(k):
    video=movie.get(k)
    im=np.zeros((1080,1920,4),np.uint8)
    h=hud(k)
    if h>0:
        im[:]=params()
        if h<1:im[:,:,3]=np.rint(im[:,:,3]*h).astype('u1')
    a=round(255*pop(k))
    if a:
        box=im[top-frame:top+H+frame,left-frame:left+W+frame]
        if h>0:assert box[:,:,3].max()==0
        box[:]=[255,255,255,a]
        box[frame:-frame,frame:-frame,:3]=video
    return im
def compose(bg,fg):
    dst=bg.copy()
    if fg[top,left,3]==255:
        dst[top-frame:top+H+frame,left-frame:left+W+frame]=fg[top-frame:top+H+frame,left-frame:left+W+frame,:3]
    else:
        img=Image.fromarray(dst)
        img.paste(Image.fromarray(fg[:,:,:3]),mask=Image.fromarray(fg[:,:,3]))
        dst=np.asarray(img)
    return dst
def h264(n,preset='fast',crf=11):
    return ['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-frames:v',str(n),'-an','-c:v','libx264','-crf',str(crf),'-preset',preset,'-threads','6','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']
def encode(path,mode,start,end):
    tmp=path.with_suffix('.working'+path.suffix)
    assert not path.exists(),path
    length=end-start
    arg=args+['-y','-f','rawvideo','-pix_fmt','rgba' if mode else 'rgb24','-s','1920x1080','-framerate','60','-i','pipe:0']
    arg+=['-vf','setsar=1','-an','-frames:v',str(length),'-c:v','qtrle','-g','1','-threads','1','-pix_fmt','argb','-video_track_timescale','60000','-movflags','+faststart'] if mode else h264(length)
    produce=fg if mode else bg
    with sp.Popen(arg+[tmp],stdin=sp.PIPE) as p:
        for k in range(start,end):p.stdin.write(memoryview(produce(k)))
        p.stdin.close()
        assert p.wait()==0
    tmp.rename(path)
def details(path,n,alpha):
    info=json.loads(sp.check_output([probe,'-v','error','-of','json','-count_frames','-show_entries','stream=codec_name,pix_fmt,avg_frame_rate,nb_read_frames,width,height,start_time,color_primaries,color_transfer,color_space:packet=flags,pts_time',path]))
    s,=info['streams']
    assert [s[a] for a in ['codec_name','pix_fmt','avg_frame_rate','nb_read_frames','width','height','start_time']]==['qtrle' if alpha else 'h264','argb' if alpha else 'yuv420p','60/1',str(n),1920,1080,'0.000000'],s
    assert len(info['packets'])==n
    assert max(abs(j/60-t) for j,t in enumerate(sorted(float(r['pts_time']) for r in info['packets'])))<1.e-6
    if alpha:assert all('K' in item['flags'] for item in info['packets'])
    else:assert s['color_primaries']==s['color_transfer']==s['color_space']=='bt709'
    print(path.name,n,s['codec_name'],round(path.stat().st_size/1e6,2),'MB',flush=True)

cues=json.loads((w/'cues.json').read_text('utf8'))
def textify(img,j):
    pic=Image.fromarray(img)
    text=cues[j][-1]
    ImageDraw.Draw(pic).text((960,1012),text,font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',39),anchor='mm',fill='white',stroke_width=3,stroke_fill='black')
    return np.asarray(pic)
def check():
    x=read_frame(prev[2],64)
    print('seam',cv.absdiff(x,bg(0)).mean(),cv.absdiff(read_frame(nxt[2],0),bg(0)).mean())
    assert cv.absdiff(x,bg(0)).mean()<3.5
    assert np.array_equal(fg(0),params()) and np.array_equal(fg(479),params())
    stamps=[0,6,15,23,35,91,153,224,253,313,380,418,445,456,468,479]
    imgs=[]
    for k in stamps:
        layer=fg(k)
        if 10<=k<=469:assert not layer[:,:left-frame,3].any()
        im=textify(compose(bg(k),layer),499)
        imgs.append(cv.resize(im,(416,234),interpolation=cv.INTER_AREA))
    cv.imwrite('review.jpg',np.vstack([np.hstack(imgs[j:j+4]) for j in range(0,len(imgs),4)])[:,:,::-1])
def produce():
    for i in range(2):
        path=w/Path(plan[2+i]).name
        if not path.exists():encode(path,i,0,N)
        details(path,N,i)
def publish():
    for nm in plan[2:]:
        orig=w/Path(nm).name
        if not Path(nm).exists():os.link(orig,nm)
        assert os.path.samefile(orig,nm)
if __name__=='__main__':
    for action in sys.argv[1:]:{'check':check,'produce':produce,'publish':publish}[action]()
