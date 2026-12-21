from drawing import *
import time
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
base=128470
cuts=[(0,239,'第八节_桌面推入与降低光速.mp4'),(239,556,'第八节_相同固有加速度的世界线.mp4'),(556,833,'第八节_瞬时共动系与距离变化.mp4')]
rows=[[base+a,base+b,name,'',0] for a,b,name in cuts]
out=w/'export'
out.mkdir(exist_ok=True)
@contextmanager
def encode(dest,width=W,rate=60,crf=13,preset='fast'):
    h=width*9//16
    args=['-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{h}','-r',str(rate),'-i','pipe:0',
          '-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1',
          '-an','-c:v','libx264','-crf',str(crf),'-preset',preset,'-threads','7',
          '-g','60','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709',
          '-color_primaries','bt709','-color_range','tv','-movflags','+faststart',dest]
    proc=sp.Popen([ff,'-hide_banner','-loglevel','error','-y']+args,stdin=sp.PIPE)
    try:yield proc.stdin
    finally:
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('encode failed')
def proof(path,n):
    meta=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams',path]))
    assert len(meta['streams'])==1
    v=meta['streams'][0]
    assert [v[k] for k in ('width','height','r_frame_rate','nb_frames','color_space','pix_fmt')]==[1920,1080,'60/1',str(n),'bt709','yuv420p']
    print(path.name,n,'frames',path.stat().st_size,flush=True)
def run(scout):
    t0=time.time()
    if scout:
        with encode(w/'motion.mp4',960,30,15,'veryfast') as stream:
            for k in [*range(0,50,2),*range(556,833,2)]:
                stream.write(cv2.resize(frame(k),(960,540),interpolation=cv2.INTER_AREA).tobytes())
    else:
        # Limit the queue to bound memory while the encoder consumes the frames.
        tex();empty_ink();background(222);params()
        with ThreadPoolExecutor(max_workers=2) as pool:
            for a,b,name in cuts:
                if '--first' in sys.argv and a:continue
                if (out/name).exists() and '--first' not in sys.argv:proof(out/name,b-a);continue
                path=out/('temp_'+name)
                with encode(path) as stream:
                    pending=[pool.submit(frame,k) for k in range(a,a+3)]
                    for k in range(a,b):
                        image=pending.pop(0).result()
                        if k+3<b:pending.append(pool.submit(frame,k+3))
                        stream.write(memoryview(np.ascontiguousarray(image)))
                        if k%120==0:print(k,round(time.time()-t0,1),flush=True)
                proof(path,b-a)
                if (out/name).exists():
                    assert not (media/name).exists() and not a
                    (out/name).rename(w/'readout-test.mp4')
                path.rename(out/name)
        (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    print('seconds',round(time.time()-t0,2),flush=True)
if __name__=='__main__':run('--preview' in sys.argv)
