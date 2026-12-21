"""Side track for the wide shots of the Weyl room. 60 fps, 1080p straight alpha."""
from pathlib import Path
import json,subprocess as sp,sys
from functools import lru_cache
from itertools import groupby
from PIL import Image
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parent/'film-parameter-overlay'))
from make import line_image,orange,ff
media=d.parents[1]/'剪辑'/'视频'
parts=[(0,350,'回望中心柱与柱坐标度规'),(350,687,'环形房间自由涡场'),(687,1125,'零测地线的重参数化')]
def state(k):
    t=min(1,max(0,(k-74)/18))
    alpha=round(255*t*t*t*(10+t*(-15+6*t)))
    # The free vortex starts being drawn at frame 467. Its nonzero component
    # finishes typesetting at 512. The optical setup stays unchanged.
    on=k>=467
    warm=min(15,max(0,547-k)) if on else 0
    return alpha,on,warm
@lru_cache(None)
def ink(alpha,on,warm):
    plate=Image.new('RGBA',(320,284))
    if alpha==0:return plate.tobytes()
    lines=[
        (0,'光速：299792458 m/s'),(32,'相机四速：视作静态观者'),
        (64,'频移：关'),(96,'光路：零测地线'),
        (136,'房间：R=9 m  H=8 m'),(168,'中心柱：R=1 m'),
        (208,'Weyl 场：'+('自由涡' if on else '关')),(240,'随身尺度：×1.000')]
    for y,text in lines:
        t=warm/15 if y==208 else 0
        col=tuple(round(255+t*(a-255)) for a in orange)
        im=line_image(text,col)
        assert im.width<=plate.width
        plate.alpha_composite(im,(0,y))
    if alpha<255:plate.putalpha(plate.getchannel('A').point(lambda p: round(p*alpha/255)))
    return plate.tobytes()
def make(a,b,tag):
    target=media/f'第八节_{tag}_场景参数.mov'
    assert not target.exists(),target
    tmp=d/f'labels-{a}.mov'
    cmd=[ff,'-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size','320x284','-framerate','60','-i','pipe:0','-an','-vf','format=argb,pad=1920:1080:13:165:color=black@0,setsar=1','-c:v','qtrle','-pix_fmt','argb','-threads','1','-video_track_timescale','60000','-movflags','+faststart',tmp]
    with sp.Popen(cmd,stdin=sp.PIPE) as p:
        for s,group in groupby(map(state,range(a,b))):
            data=ink(*s)
            for _ in group:p.stdin.write(data)
        p.stdin.close()
        assert p.wait()==0
    v,=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams','-count_frames',tmp]))['streams']
    details=[v[k] for k in ('width','height','avg_frame_rate','nb_read_frames','codec_name','pix_fmt')]
    print(target.name,details,flush=True)
    assert details==[1920,1080,'60/1',str(b-a),'qtrle','argb']
    tmp.rename(target)
if __name__=='__main__':
    for cut in parts:make(*cut)