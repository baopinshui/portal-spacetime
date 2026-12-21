from pathlib import Path
import json,subprocess as sp,sys
from PIL import Image
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parent/'film-parameter-overlay'))
from make import line_image,orange,ff
project=d.parents[1]
media=project/'剪辑'/'视频'
tag='第八节_纯类空测地线与尺度和乐'
v1=media/(tag+'.mp4')
v2=media/(tag+'_场景参数.mov')
preview=project/'视频输出'/(tag+'_含侧标.mp4')
from scene import N,begin,finish
frames=json.loads((d/'poses.json').read_text())
assert len(frames)==N
def verify(file,label=False):
    v,=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams','-count_frames',file]))['streams']
    desc=[v[k] for k in ('width','height','avg_frame_rate','nb_read_frames','codec_name','pix_fmt','start_time')]
    print(file.name,desc,flush=True)
    assert desc==[1920,1080,'60/1',str(N),'qtrle' if label else 'h264','argb' if label else 'yuv420p','0.000000']
    if not label: assert v['color_space']=='bt709'
def panels():
    base=Image.new('RGBA',(320,316))
    lines=[(0,'光速：299792458 m/s'),(32,'相机四速：视作静态观者'),
           (136,'房间：R=9 m  H=8 m'),(168,'中心柱：R=1 m'),(208,'Weyl 场：自由涡')]
    for y,text in lines:
        im=line_image(text,(255,255,255))
        assert im.width<=base.width
        base.alpha_composite(im,(0,y))
    def change(group,position,words,t):
        a=min(1,max(0,(35-t)/15))
        color=tuple(round(255+(p-255)*a) for p in orange)
        ink=line_image(words,color)
        assert ink.width<=320
        group.alpha_composite(ink,(0,position))
    for k,pose in enumerate(frames):
        plate=base.copy()
        assert pose['c']==299792458 and pose['scale']==pose['chair']['scale']==2
        assert pose['spacelike']==(k>=begin)
        change(plate,64,'频移：'+('开' if pose['shift'] else '关'),k-begin if k>=begin else 99)
        change(plate,96,'光路：'+('纯类空测地线' if pose['spacelike'] else '零测地线'),k-finish if k>=begin else 99)
        change(plate,240,'随身尺度：×2.000',k+25)
        change(plate,272,'椅子尺度：×2.000',k+23)
        yield plate.tobytes()
def labels():
    tmp=d/'side.mov'
    assert not v2.exists()
    cmd=[ff,'-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size','320x316','-framerate','60','-i','pipe:0','-an','-vf','format=argb,pad=1920:1080:13:165:color=black@0,setsar=1','-c:v','qtrle','-pix_fmt','argb','-threads','1','-video_track_timescale','60000','-movflags','+faststart',tmp]
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        for data in panels():p.stdin.write(data)
        p.stdin.close()
        assert p.wait()==0
    verify(tmp,True)
    tmp.rename(v2)
def master():
    assert not v1.exists()
    assert all((d/'corrected'/f'{i:03d}.png').exists() for i in range(N))
    base=[ff,'-v','error','-xerror','-y','-framerate','60','-i',d/'corrected'/'%03d.png']
    fmt='scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p'
    codec=['-frames:v',str(N),'-an','-c:v','libx264','-crf','11','-preset','fast','-threads','6','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']
    tmp=d/'master.mp4'
    sp.run(base+['-vf',fmt]+codec+[tmp],check=True)
    verify(tmp)
    tmp.rename(v1)
def review():
    assert not preview.exists()
    tmp=d/'review.mp4'
    base=[ff,'-v','error','-xerror','-y','-framerate','60','-i',d/'corrected'/'%03d.png','-i',v2]
    fmt='[0:v][1:v]overlay=format=rgb,scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p'
    codec=['-frames:v',str(N),'-an','-c:v','libx264','-crf','14','-preset','fast','-threads','6','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']
    sp.run(base+['-filter_complex',fmt]+codec+[tmp],check=True)
    verify(tmp)
    tmp.rename(preview)
if __name__=='__main__':
    if 'side' in sys.argv:labels()
    if 'base' in sys.argv:master()
    if 'check' in sys.argv:review()