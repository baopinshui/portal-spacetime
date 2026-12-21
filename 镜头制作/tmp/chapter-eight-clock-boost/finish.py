"""Two media files for Premiere, and review from actual Premiere exports."""
import json, os, sys, subprocess as sp
from pathlib import Path
from PIL import Image
from scene import here, N, start, end, switch
from formula import frame
sys.path.insert(0,str(here.parent/'film-parameter-overlay'))
from make import line_image, orange, ff
root=here.parents[1]
media=root/'剪辑'/'视频'
project=root/'剪辑'/'传送门.prproj'
tag='第八节_四矢量的尺度变换与柱钟_黄字加绕两圈'
v1=media/(tag+'.mp4')
v2=media/(tag+'_场景参数.mov')
preview=root/'视频输出'/(tag+'_PR预览.mp4')
frames=json.loads((here/'poses.json').read_text('utf8'))
assert len(frames)==N
probe=ff.with_name('ffprobe.exe')
def verify(path,n,labels=False):
    stream,=json.loads(sp.check_output([probe,'-v','error','-of','json','-show_streams','-count_frames',path]))['streams']
    desc=[stream[k] for k in ('width','height','avg_frame_rate','nb_read_frames','codec_name','pix_fmt','start_time')]
    print(path.name,desc,flush=True)
    assert desc==[1920,1080,'60/1',str(n),'qtrle' if labels else 'h264','argb' if labels else 'yuv420p','0.000000']
    if not labels: assert stream['color_space']=='bt709'

def panels():
    plate=Image.new('RGBA',(320,316))
    lines=[(0,'光速：299792458 m/s'),(32,'相机四速：视作静态观者'),
           (136,'房间：R=9 m  H=8 m'),(168,'中心柱：R=1 m'),
           (208,'Weyl 场：自由涡'),(272,'椅子尺度：×2.000')]
    for y,s in lines: plate.alpha_composite(line_image(s,(255,255,255)),(0,y))
    old={64:'频移：关',96:'光路：纯类空测地线',240:'随身尺度：×2.000'}
    changes={j:-99 for j in old}
    for k,p in enumerate(frames):
        assert p['c']==299792458 and p['chair']['scale']==2 and p['p']==[0,0,0]
        assert p['spacelike']==(k<switch) and p['shift']==(k>=switch)
        path='零测地线' if not p['spacelike'] else ('纯类空测地线' if p['restTime']==0 else '类空测地线')
        dynamic={64:'频移：'+('开' if p['shift'] else '关'),96:'光路：'+path,240:f"随身尺度：×{p['scale']:.3f}"}
        layer=plate.copy()
        for y,s in dynamic.items():
            if old[y]!=s:changes[y]=k
            f=min(1,max(0,(changes[y]+35-k)/15))
            c=tuple(round(255+f*(x-255)) for x in orange)
            line=line_image(s,c)
            assert line.width<=320
            layer.alpha_composite(line,(0,y))
        old=dynamic
        yield layer
    print('side panel',old,changes,flush=True)

def pipe(args,src):
    with sp.Popen(args,stdin=sp.PIPE) as proc:
        try:
            for data in src:proc.stdin.write(data)
        finally:proc.stdin.close()
        assert proc.wait()==0

def labels():
    assert not v2.exists(),v2
    out=here/'side.mov'
    cmd=[ff,'-v','error','-xerror','-y','-f','rawvideo','-pixel_format','rgba','-video_size','320x316','-framerate','60','-i','pipe:0',
         '-an','-vf','format=argb,pad=1920:1080:13:165:color=black@0,setsar=1','-c:v','qtrle','-pix_fmt','argb','-threads','1',
         '-video_track_timescale','60000','-movflags','+faststart',out]
    pipe(cmd,(panel.tobytes() for panel in panels()))
    verify(out,N,True)
    out.rename(v2)

def encode(n,crf=11):
    return ['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p',
            '-frames:v',str(n),'-an','-c:v','libx264','-crf',str(crf),'-preset','fast','-threads','6','-g','60',
            '-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']

def master():
    assert not v1.exists(),v1
    assert len(list((here/'full').glob('*.png')))==N
    tmp=here/'main.mp4'
    args=[ff,'-v','error','-xerror','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-framerate','60','-i','pipe:0']+encode(N)+[tmp]
    def render():
        for k in range(N):
            if k%120==0:print('master',k,flush=True)
            yield memoryview(frame(k))
    pipe(args,render())
    verify(tmp,N)
    tmp.rename(v1)

lead=60
def review():
    assert not preview.exists(),preview
    n=N+lead
    folder=here/'premiere'
    assert all((folder/f'{i}.png').exists() for i in range(start-lead,end))
    tmp=here/'preview.mp4'
    inputs=['-framerate','60','-start_number',str(start-lead),'-i',folder/'%06d.png']
    sp.run([ff,'-v','error','-xerror','-y']+inputs+encode(n,14)+[tmp],check=True)
    verify(tmp,n)
    tmp.rename(preview)

if __name__=='__main__':
    for name in sys.argv[1:]:{'labels':labels,'master':master,'review':review}[name]()
