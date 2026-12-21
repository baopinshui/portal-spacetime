from pathlib import Path
import subprocess as sp,os,sys,json
import numpy as np,cv2
d=Path(__file__).resolve().parent
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
media=d.parents[1]/'剪辑'/'视频'
preview=d.parents[1]/'视频输出'/'第八节_球面平行输运与Weyl几何_连看.mp4'
cuts=[(0,289,'第八节_球面切空间与平行输运.mp4'),(289,658,'第八节_Weyl场与矢量模长.mp4')]
def read(i):
    return cv2.imdecode(np.fromfile(d/'clean'/f'{i:03}.png',np.uint8),1)
def check(video,n):
    v,=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams','-count_frames',video]))['streams']
    desc=[v[k] for k in ('width','height','avg_frame_rate','nb_read_frames','color_space','pix_fmt')]
    print(video.name,desc,flush=True)
    assert desc==[1920,1080,'60/1',str(n),'bt709','yuv420p']
def make(a,b,clip):
    assert all((d/'clean'/f'{i:03}.png').stat().st_size>0 for i in range(a,b))
    out=media/clip
    assert not out.exists(),out
    temp=d/f'master_{a}.mp4'
    sp.run([ff,'-loglevel','error','-y','-framerate','60','-start_number',str(a),'-i',d/'clean/%03d.png','-frames:v',str(b-a),'-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p','-c:v','libx264','-crf','12','-preset','fast','-threads','6','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',temp],check=True)
    check(temp,b-a)
    temp.rename(out)
    print(out,flush=True)
def combine():
    assert not preview.exists()
    lst=d/'shots.txt'
    lst.write_text("".join("file '"+(media/f).as_posix()+"'\n" for _,_,f in cuts),'utf8')
    temp=d/'joined.mp4'
    sp.run([ff,'-loglevel','error','-y','-f','concat','-safe','0','-i',lst,'-an','-c:v','copy','-movflags','+faststart',temp],check=True)
    check(temp,658)
    cap=cv2.VideoCapture(str(temp))
    last=None;changes=[];lumas=[]
    for i in range(658):
        ok,im=cap.read()
        assert ok,i
        thumb=cv2.resize(im,(480,270),interpolation=cv2.INTER_AREA)
        if i:changes.append(np.mean(cv2.absdiff(last,thumb)))
        last=thumb
        lumas.append(thumb.mean())
    cap.release()
    print('ranges',min(lumas),max(lumas))
    peak=np.argsort(changes)[-10:]+1
    print('peak differences',[(int(j),round(float(changes[j-1]),2)) for j in peak])
    print('edit',np.round(changes[284:293],3))
    print('corners',[(j,np.round(changes[j-2:j+2],3)) for j in [83,126,169,212,405,458,511,564]])
    assert min(lumas)>45
    temp.rename(preview)
    print(preview)
if __name__=='__main__':
    for j,(a,b,f) in enumerate(cuts):
        if str(j) in sys.argv:make(a,b,f)
    if 'join' in sys.argv:combine()