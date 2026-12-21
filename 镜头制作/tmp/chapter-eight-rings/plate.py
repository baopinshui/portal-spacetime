from render import *
from contextlib import contextmanager
clean=here/'第八节_分镜墙组字与回推_无字幕.mp4'
short=here/'第八节_分镜墙组字_预览.mp4'
full=here/'第八节_分镜墙组字_完整回顾.mp4'
fmt=(1920,1080)
@contextmanager
def movie(path,crf=13,keyframes=()):
    cmd=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-r','60','-i','pipe:0',
         '-filter_threads','2','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1',
         '-an','-pix_fmt','yuv420p','-c:v','libx264','-crf',str(crf),'-preset','fast','-threads','6',
         '-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']
    if keyframes:cmd+=['-force_key_frames',','.join(str(k/60) for k in keyframes)]
    with sp.Popen(cmd+[path],stdin=sp.PIPE) as proc:
        try:yield proc.stdin
        finally:proc.stdin.close()
        if proc.wait():raise RuntimeError(path)
def build():
    rd=Render(2)
    t0=time.perf_counter()
    with movie(clean,12) as out:
        for i,orig in enumerate(recap.decode(old,0,recap.count,fmt)):
            f=recap.start+i
            im=rd.frame(f,orig)
            if f in [start+59,start+164]:save(im,f'preview-{f}.png')
            out.write(im.data)
            if i%120==0: print(i, round(time.perf_counter()-t0,1),flush=True)
    print('Rendered',i+1,round(time.perf_counter()-t0,1),flush=True)
if __name__=='__main__':build()
