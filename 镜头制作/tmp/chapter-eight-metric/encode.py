from pathlib import Path
import subprocess as sp,json,os
import cv2,numpy as np
d=Path(__file__).resolve().parent
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
media=d.parents[1]/'剪辑'/'视频'
clip=media/'第八节_回到书桌与度规相容性.mp4'
a,b=128597,128954
def frame(k):
    return (d/'flight'/f'{k:03}.png') if k<114 else (d/'desk/000.png')
def diff(x,y):
    return np.mean(cv2.absdiff(x,y))
def read(f):return cv2.imdecode(np.fromfile(f,np.uint8),1)
if __name__=='__main__':
    assert not clip.exists()
    assert diff(read(d.parent/'chapter-eight-holonomy/fixed/265.png'),read(frame(0)))==0
    print('difference when room is outside frame',diff(read(d/'flight/114.png'),read(frame(114))))
    for k in range(115):
        assert frame(k).stat().st_size>0
    dst=d/'master.mp4'
    cmd=[ff,'-v','error','-y','-framerate','60','-i',d/'flight/%03d.png','-framerate','60','-i',d/'desk/000.png','-filter_complex','[0:v]trim=end_frame=114,setpts=PTS-STARTPTS[move];[1:v]tpad=stop_mode=clone:stop=242,setpts=PTS-STARTPTS[hold];[move][hold]concat=n=2:v=1:a=0,scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p[all]','-map','[all]','-an','-r','60','-c:v','libx264','-crf','12','-preset','fast','-threads','6','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',dst]
    sp.run(cmd,check=True)
    v,=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams','-count_frames',dst]))['streams']
    print([v[k] for k in ('width','height','avg_frame_rate','nb_read_frames','color_space','pix_fmt')])
    assert [v[k] for k in ('width','height','avg_frame_rate','nb_read_frames','color_space','pix_fmt')]==[1920,1080,'60/1',str(b-a),'bt709','yuv420p']
    cap=cv2.VideoCapture(str(dst))
    prev=None;changes=[]
    for i in range(b-a):
        ok,x=cap.read()
        assert ok
        thumb=cv2.resize(x,(480,270),interpolation=cv2.INTER_AREA)
        assert thumb.mean()>35
        if i:changes.append(diff(prev,thumb))
        prev=thumb
    cap.release()
    print('motion peak',np.argmax(changes)+1,max(changes),'settle',np.round(changes[105:117],2),'hold',max(changes[114:]))
    dst.rename(clip)
    print(clip)
