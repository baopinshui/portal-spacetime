from film import *
import os,subprocess as sp
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
folder=d.parents[1]/'剪辑'/'视频'
preview=d.parents[1]/'视频输出'/'第八节_回望中心柱与自由涡_连看.mp4'
cuts=[
(0,350,'第八节_回望中心柱与柱坐标度规.mp4'),
(350,687,'第八节_环形房间自由涡场.mp4'),
(687,1125,'第八节_零测地线的重参数化.mp4')]
def check(video,n):
    v,=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams','-count_frames',video]))['streams']
    desc=[v[k] for k in ('width','height','avg_frame_rate','nb_read_frames','color_space','pix_fmt')]
    print(video.name,desc,flush=True)
    assert desc==[1920,1080,'60/1',str(n),'bt709','yuv420p']
def frame(i):
    return compose(i,cv.imread(str(d/'full'/f'{i:04}.png')))
def make(a,b,f):
    src=d/f'master_{a}.mp4'
    assert not (folder/f).exists()
    args=[ff,'-loglevel','error','-y','-f','rawvideo','-vcodec','rawvideo','-s','1920x1080','-framerate','60','-pix_fmt','bgr24','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p','-c:v','libx264','-crf','11','-preset','fast','-threads','6','-g','60','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',src]
    with sp.Popen(args,stdin=sp.PIPE) as proc:
        try:
            for i in range(a,b):
                im=frame(i)
                proc.stdin.write(memoryview(im))
                if i%100==0:print('frame',i,flush=True)
        finally:proc.stdin.close()
        assert proc.wait()==0
    check(src,b-a)
    src.rename(folder/f)
def join():
    assert not preview.exists()
    lst=d/'cuts.txt'
    lst.write_text("".join("file '"+(folder/f).as_posix()+"'\n"+f'duration {(b-a)/60:.9f}\n' for a,b,f in cuts),'utf8')
    temp=d/'joined.mp4'
    sp.run([ff,'-loglevel','error','-y','-f','concat','-safe','0','-i',lst,'-an','-c:v','copy','-movflags','+faststart',temp],check=True)
    check(temp,1125)
    cap=cv.VideoCapture(str(temp))
    last=None;changes=[];lumas=[]
    for i in range(1125):
        ok,im=cap.read()
        assert ok,i
        thumb=cv.resize(im,(480,270),interpolation=cv.INTER_AREA)
        if i:changes.append(np.mean(cv.absdiff(last,thumb)))
        last=thumb
        lumas.append(thumb.mean())
    cap.release()
    print('min/max',min(lumas),max(lumas))
    for i,j in [(0,100),(100,350),(350,687),(687,1124)]:
        ar=np.array(changes[i:j])
        print(i,j,'peak',ar.max(),np.argmax(ar)+i+1)
    for k in [349,686]:
        print(k+1,np.round(changes[k-2:k+3],3))
    assert min(lumas)>45
    temp.rename(preview)
    print(preview)
if __name__=='__main__':
    assert np.array_equal(cv.imread(str(d.parent/'chapter-eight-sphere/clean/624.png')),frame(0))
    for i,c in enumerate(cuts):
        if str(i) in sys.argv:make(*c)
    if 'join' in sys.argv:join()