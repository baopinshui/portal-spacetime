import subprocess as sp,sys,json,os
from pathlib import Path
d=Path(__file__).resolve().parent
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
media=d.parents[1]/'剪辑'/'视频'
name='第八节_大小的和乐_Weyl几何_定轨绕柱升格.mp4'
def encode(src,final=False):
    dest=media/name if final else d/(src+'.mp4')
    assert not dest.exists()
    files=[d/src/f'{k:03}.png' for k in range(305)]
    assert all(f.exists() and f.stat().st_size>0 for f in files)
    temp=d/('encode-'+src+'.mp4')
    sp.run([ff,'-v','error','-y','-framerate','60','-i',d/src/'%03d.png','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p','-c:v','libx264','-crf','12' if final else '16','-preset','fast','-threads','6','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',temp],check=True)
    v,=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams','-count_frames',temp]))['streams']
    print(temp,[v[k] for k in ('width','height','avg_frame_rate','nb_read_frames','color_space','pix_fmt')])
    assert [v[k] for k in ('avg_frame_rate','nb_read_frames','color_space','pix_fmt')]==['60/1','305','bt709','yuv420p']
    if final:assert (v['width'],v['height'])==(1920,1080)
    temp.rename(dest)
    print(dest,dest.stat().st_size)
if __name__=='__main__':encode(sys.argv[1],'--master' in sys.argv)
