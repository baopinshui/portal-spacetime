from curve import *
from contextlib import contextmanager
import json
from itertools import islice
sys.path.insert(0,str(here.parent/'chapter-six-intuition'))
from captions import captions
project=root/'剪辑/传送门.prproj'
dest=root/'视频输出/第八节_引力势固定引线与连续过门.mp4'
def check():
    steps=np.diff([distance(k) for k in range(launch,land-settle+1)])
    assert np.max(abs(steps-speed))<1e-10
    for f in crossings:
        a,b=int(f),int(f)+1
        i,_,pos1,u1=state(a)
        j,_,pos2,u2=state(b)
        gap=np.linalg.norm(pos2-pos1+[0,art.lower-art.upper])
        print('cross',begin+a,begin+b,'speed',speed,'displacement',gap,'phi',u1,u2)
        assert j==1+i and abs(gap-speed)<.01 and 0<u1-u2<.4
        assert abs(state(f-.0001)[-1]-state(f+.0001)[-1])<.0001
    print('cursor',state(382)[3],'J/kg')
    ref=np.array(render(382))
    for k in [50,299,382,405,406,565,590,607,610,611,695,721,761]:
        im=np.array(render(k))
        for ya,yb,xa,xb in [(590,621,720,842),(628,660,720,780),(629,660,872,921)]:
            assert np.array_equal(im[ya:yb,xa:xb],ref[ya:yb,xa:xb])
    print('stationary labels OK',flush=True)

@contextmanager
def encoder(file,n,half=False):
    filt='scale='+('960:540:flags=lanczos:' if half else '')+'in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1'
    args=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','60','-i','pipe:0','-filter_threads','3','-an','-vf',filt,
          '-c:v','libx264','-crf','15' if half else '12','-preset','fast','-threads','6','-pix_fmt','yuv420p','-color_range','tv',
          '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',file]
    with sp.Popen(args,stdin=sp.PIPE) as p:
        yield p.stdin
        p.stdin.close()
        assert p.wait()==0
    if not half:probe(file,n)
def draft():
    check()
    with encoder(here/'short.mp4',300,True) as dst:
        for f in range(355,655):dst.write(render(f).tobytes())
def full():
    stream=frames()
    for n,name in zip([dur,end-join],names):
        with encoder(here/name,n) as dst:
            for im in islice(stream,n):dst.write(im.tobytes())
        print('finished',name,n,flush=True)
    assert next(stream,None) is None

def clock(k):
    t=round(100*k/60)
    return f'0:{t//6000:02}:{(t//100)%60:02}.{t%100:02}'
def review():
    duration=dur+92
    ass=(origin/'dialogue.ass').read_text('utf-8-sig').split('Dialogue:')[0]
    for a,b,s in captions(project):
        if a<begin+duration and b>begin:
            ass+=f'Dialogue: 0,{clock(max(a,begin)-begin)},{clock(min(b,begin+duration)-begin)},Film,,0,0,0,,{s}\n'
    (here/'current.ass').write_text(ass,'utf-8-sig')
    chain='[0:v]settb=1/60,setpts=N[x];[1:v]settb=1/60,setpts=N[y];[x][y]concat=n=2:v=1:a=0,settb=1/60,setpts=N,ass=current.ass[v]'
    out=here/dest.name
    sp.run([ff,'-v','error','-y','-i',names[0],'-i',names[1],'-filter_complex_threads','3','-filter_complex',chain,'-map','[v]','-frames:v',str(duration),'-r','60','-an',
            '-c:v','libx264','-crf','14','-preset','fast','-threads','6','-pix_fmt','yuv420p','-color_range','tv',
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',out],cwd=here,check=True)
    probe(out,duration)
    print('preview',out,flush=True)
def publish():
    for name in names+[dest.name]:
        file=here/name
        target=dest if name==dest.name else media/name
        if not target.exists():os.link(file,target)
        assert os.path.samefile(file,target)
if __name__=='__main__':
    for mode in sys.argv[1:]:
        {'draft':draft,'full':full,'review':review,'publish':publish,'check':check}[mode]()

