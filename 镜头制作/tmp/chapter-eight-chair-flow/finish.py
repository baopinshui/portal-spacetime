from pathlib import Path
import json,subprocess as sp,sys
from PIL import Image
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parent/'film-parameter-overlay'))
from make import line_image,orange,ff
project=d.parents[1]
media=project/'剪辑'/'视频'
tag='第八节_左甩椅子与顺时针绕行_频移'
v1=media/(tag+'_走时修正.mp4')
v2=media/(tag+'_场景参数.mov')
preview=project/'视频输出'/(tag+'_走时修正_含侧标.mp4')
frames=[a[len(a)//2] for a in json.loads((d/'flight.json').read_text())]
assert len(frames)==356
def verify(file,label=False):
    v,=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams','-count_frames',file]))['streams']
    desc=[v[k] for k in ('width','height','avg_frame_rate','nb_read_frames','codec_name','pix_fmt','start_time')]
    print(file.name,desc,flush=True)
    assert desc==[1920,1080,'60/1','356','qtrle' if label else 'h264','argb' if label else 'yuv420p','0.000000']
    if not label: assert v['color_space']=='bt709'
def panels():
    bg=Image.new('RGBA',(320,316))
    lines=[(0,'光速：299792458 m/s'),(32,'相机四速：视作静态观者'),(96,'光路：零测地线'),
           (136,'房间：R=9 m  H=8 m'),(168,'中心柱：R=1 m'),(208,'Weyl 场：自由涡')]
    for y,text in lines:
        bg.alpha_composite(line_image(text,(255,255,255)),(0,y))
    last=[-80,-80];value=['1.000','1.000']
    for k,pose in enumerate(frames):
        plate=bg.copy()
        transition=min(1,max(0,(35-k)/15))
        frequency=tuple(round(255+transition*(a-255)) for a in orange)
        plate.alpha_composite(line_image('频移：开',frequency),(0,64))
        for j,(name,o) in enumerate([('随身尺度',pose),('椅子尺度',pose['chair'])]):
            v=f"{o['scale']:.3f}"
            if v!=value[j]:last[j]=k
            value[j]=v
            warm=min(1,max(0,(last[j]+35-k)/15))
            col=tuple(round(255+warm*(a-255)) for a in orange)
            im=line_image(name+'：×'+v,col)
            assert im.width<=plate.width
            if j==1 and k<30:
                if k<=13:continue
                x=(k-13)/17
                im=im.copy()
                im.putalpha(im.getchannel('A').point(lambda p:round(p*x*x*x*(10+x*(-15+6*x)))))
            plate.alpha_composite(im,(0,240+32*j))
        yield plate.tobytes()
    print('last change',last,value,flush=True)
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
    assert all((d/'corrected'/f'{i:03d}.png').exists() for i in range(356))
    base=[ff,'-v','error','-xerror','-y','-framerate','60','-i',d/'corrected'/'%03d.png']
    fmt='scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p'
    codec=['-frames:v','356','-an','-c:v','libx264','-crf','11','-preset','fast','-threads','6','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']
    tmp=d/'master.mp4'
    sp.run(base+['-vf',fmt]+codec+[tmp],check=True)
    verify(tmp)
    tmp.rename(v1)
def review():
    assert not preview.exists()
    tmp=d/'review.mp4'
    base=[ff,'-v','error','-xerror','-y','-framerate','60','-i',d/'corrected'/'%03d.png','-i',v2]
    fmt='[0:v][1:v]overlay=format=rgb,scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p'
    codec=['-frames:v','356','-an','-c:v','libx264','-crf','14','-preset','fast','-threads','6','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']
    sp.run(base+['-filter_complex',fmt]+codec+[tmp],check=True)
    verify(tmp)
    tmp.rename(preview)
if __name__=='__main__':
    if 'side' in sys.argv:labels()
    if 'base' in sys.argv:master()
    if 'check' in sys.argv:review()