from pathlib import Path
import subprocess as sp, os,json
w=Path(__file__).resolve().parent
old=w.parent/'chapter-seven-center-split'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
def run(*args):sp.run([ff,'-v','error','-y',*args],check=True)
base='第七节_双机位_A门上方俯看出射.mp4'
push='第七节_上推至A门上方俯视分屏.mp4'
hud='第七节_双机位出门后五秒_参数与应力色标.mov'
n=json.loads((w/'timing.json').read_text())['frames']
codec=['-an','-c:v','libx264','-crf','15','-preset','fast','-threads','4','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']
run('-i',w/'left.mp4','-i',old/'right.mp4','-i',w/'right-tail.mp4',
    '-filter_complex','[0:v]crop=960:1080:480:0[l];[1:v]crop=960:1080:480:0[r0];[2:v]crop=960:1080:480:0[r1];[r0][r1]concat=n=2:v=1:a=0[r];[l][r]hstack=2,drawbox=x=959:y=0:w=2:h=ih:color=white@0.85:t=fill,setsar=1[v]',
    '-map','[v]','-r','60','-frames:v',str(n),*codec,w/base)
# Reuse the exact per-frame displacement of the editable parameter overlay.
u='(n/36)';y=f'2*round(540*{u}^3*(10-15*{u}+6*{u}^2))'
run('-i',old/'previous.mp4','-i',w/base,'-filter_complex',
    '[1:v]trim=end_frame=1,loop=loop=35:size=1:start=0,setpts=N/(60*TB)[initial];[0:v][initial]vstack=2,crop=w=1920:h=1080:x=0:y='+y+',setsar=1[v]',
    '-map','[v]','-r','60','-frames:v','36',*codec,w/push)
run('-loop','1','-framerate','60','-i',old/'分屏参数.png','-frames:v',str(n),'-vf','setsar=1','-an','-c:v','qtrle','-pix_fmt','argb','-threads','2',w/hud)
for name,size in [(base,n),(push,36),(hud,n)]:
    v=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-show_streams','-of','json',w/name]))['streams'][0]
    assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1920,1080,'60/1',size)
    final=w.parents[1]/'剪辑/视频'/name
    if not final.exists():os.link(w/name,final)
    assert os.path.samefile(w/name,final)
print('verified',n,flush=True)
