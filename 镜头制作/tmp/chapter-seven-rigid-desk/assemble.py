from pathlib import Path
from io import BytesIO
from contextlib import contextmanager
import json,os,subprocess as sp
from PIL import Image

w=Path(__file__).resolve().parent
root=w.parents[1]
media=root/'剪辑/视频'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
probe=ff.with_name('ffprobe.exe')
size=(1920,1080)
base=116056
cuts=[0,199,451,663,915]
names=['第七节_书桌_受力与刚体近似.mp4','第七节_书桌_快慢过门计时.mp4','第七节_书桌_方门圆盘弯轨反例.mp4','第七节_书桌_出口俯视自转对照.mp4']
prior='第七节_偏心翻转门_角滞留与出射旋转.mp4'
new_prior='第七节_偏心翻转门_旋转接书桌.mp4'
old_alpha='第七节_书桌滑入_上一镜参数.mov'
alpha='第七节_书桌滑入_参数向左退出.mov'
revised=['第七节_书桌_棋盘块剪切应变.mp4','第七节_书桌_棋盘块快慢过门.mp4','第七节_书桌_棋盘块转方门圆盘.mp4']

def edge(k):
    t=min(1,k/42)
    return round(1920*(1-t**3*(10-15*t+6*t*t)))

@contextmanager
def encoder(path,transparent=False):
    rgb=['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-crf','15','-preset','fast','-threads','6','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart']
    rgba=['-c:v','qtrle','-threads','2','-pix_fmt','argb']
    temp=w/(path.stem+'.pending'+path.suffix)
    p=sp.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgba' if transparent else 'rgb24','-s','1920x1080','-r','60','-i','-','-an',*(rgba if transparent else rgb),temp],stdin=sp.PIPE)
    try:yield p.stdin
    finally:p.stdin.close();result=p.wait()
    if result:raise RuntimeError(temp)
    os.replace(temp,path)

def background():
    p=sp.Popen([ff,'-v','error','-i',w/'旋转衔接全长.mp4','-an','-vf','trim=start_frame=125,scale=in_color_matrix=bt709:out_range=pc','-pix_fmt','rgb24','-f','rawvideo','-threads','1','-'],stdout=sp.PIPE)
    try:
        for k in range(43):yield Image.frombytes('RGB',size,p.stdout.read(1920*1080*3))
    finally:p.stdout.close();p.wait()

def assemble():
    outgoing=background()
    for j,name in enumerate(revised):
        with encoder(w/name) as sink:
            for k in range(cuts[j],cuts[j+1]):
                with Image.open(w/'frames'/f'{k:04}.jpg') as desk:
                    if k<=42:
                        old=next(outgoing);x=edge(k);image=Image.new('RGB',size)
                        image.paste(old,(x-size[0],0));image.paste(desk,(x,0))
                    else:image=desk
                    sink.write(image.tobytes())
        print(name,flush=True)
    outgoing.close()
    source=media/'数学角标修订/第七节_偏心翻转门_角滞留与出射旋转_场景参数.mov'
    hud=Image.open(BytesIO(sp.check_output([ff,'-v','error','-ss','18.50','-i',source,'-frames:v','1','-c:v','png','-pix_fmt','rgba','-f','image2pipe','-']))).convert('RGBA')
    with encoder(w/alpha,True) as sink:
        for k in range(42):
            im=Image.new('RGBA',size);im.paste(hud,(edge(k)-size[0],0));sink.write(im.tobytes())

def rotation():
    prefix=w/'rotation-prefix.mp4'
    tail=w/'rotation-before-slide.mp4'
    full=w/'旋转衔接全长.mp4'
    def run(args):sp.run([ff,'-v','error','-y',*args],check=True)
    # Source frame 1000 starts a closed GOP. Retain the previous 1000 source packets.
    run(['-i',media/prior,'-map','0:v','-frames:v','1000','-c:v','copy',prefix])
    run(['-i',full,'-map','0:v','-frames:v','125','-c:v','libx264','-crf','13','-preset','fast','-threads','5','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',tail])
    manifest=w/'rotation-concat.txt'
    manifest.write_text("file 'rotation-prefix.mp4'\nduration 16.666666667\nfile 'rotation-before-slide.mp4'\n",'ascii')
    run(['-f','concat','-safe','0','-i',manifest,'-c','copy','-movflags','+faststart',w/new_prior])

def verify():
    rows=[[0,114931,base,prior,new_prior],[1,base,base+42,old_alpha,alpha]]
    rows += [[0,base+cuts[i],base+cuts[i+1],names[i],name] for i,name in enumerate(revised)]
    for track,a,b,old,name in rows:
        p=w/name;s=json.loads(sp.check_output([probe,'-v','error','-count_frames','-show_streams','-of','json',p]))['streams']
        assert len(s)==1 and s[0]['codec_type']=='video'
        v=s[0];assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'60/1',b-a),(name,v)
        if track:assert v['pix_fmt']=='argb'
        dst=media/name
        if not dst.exists():os.link(p,dst)
        assert os.path.samefile(p,dst)
    (w/'revision.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')

if __name__=='__main__':rotation();assemble();verify()
