from shotcut import *
import re,shutil,json,subprocess as sp
from functools import lru_cache
old=work.parent/'chapter-eight-upright'
names=['第八节_零厚门框切开方块_近景.mp4','第八节_门框恢复厚度.mp4']
rows=[[start+252,start+608,names[0],'',0],[start+608,start+951,names[1],'',0]]
white=(255,255,255);orange=(255,157,57)
@lru_cache(200)
def ink(s,active):
    return m.old.prior.line_image(s,orange if active else white)
def header(im,k):
    def put(s,y,lit=False):
        paste(im,ink(s,lit),(13,165+y))
    put('光速：299792458 m/s',0)
    put('相机四速：视作静态观者',32)
    put('频移：开',64);put('光路：零测地线',96)
    put('门对：R=2 m',136)
    a=thickness(k)
    def fmt(v):return f'{v:.3g}' if v>=.0001 or v==0 else f'{v:.7f}'.rstrip('0')
    put('a='+fmt(a)+' m  h'+('≈' if a else '=')+fmt(2*a/pi)+' m',168,263<=k<367 or 609<=k<758)
    put('双门：静止',208,k<273)
    if 370<=k<669:put('方块：尘埃',248,k<400)
def frame(k):
    path=raw if k>=451 else old/'raw'
    im=Image.frombytes('RGB',(1920,1080),(path/f'{k}.rgb').read_bytes())
    header(im,k)
    return im
def encode():
    stats=np.loadtxt(raw/'stats.csv',delimiter=',')
    assert np.array_equal(np.sort(stats[:,0]),np.arange(451,951)) and np.isfinite(stats).all()
    assert stats[:,2].max()<.001 and stats[:,3].min()>0
    assert lightspeed(252)==299792458 and thickness(337)==0. and thickness(728)==.3
    print('max residual',stats[:,2].max())
    for a,b,nm,_,_ in rows:
        dst=work/nm
        if not dst.exists():
            with encoder(dst,b-a) as enc:
                for k in range(a-start,b-start):
                    enc.write(frame(k).tobytes())
                    if k%100==0:print(k,flush=True)
        proof(dst,b-a,(1920,1080))
def install():
    for a,b,nm,_,_ in rows:
        proof(work/nm,b-a,(1920,1080))
        if not (media/nm).exists():shutil.copy2(work/nm,media/nm)
        assert (media/nm).read_bytes()==(work/nm).read_bytes()
    links=[[start+252,start+608,'第八节_零厚门框切开方块_正立.mp4',names[0]],[start+608,start+951,'',names[1]]]
    (work/'edits.json').write_text(json.dumps(links,ensure_ascii=False),'utf8')
    s=(old/'check.jsx').read_text('utf-8-sig').replace(old.as_posix(),work.as_posix())
    s=re.sub(r'var samples=\[.*?\]','var samples='+str([start+x for x in [251,252,460,486,525,565,607,608,643,669,699,728,812,950,951]]),s)
    (work/'check.jsx').write_text(s,'utf-8-sig')
    j=work/'join.txt'
    j.write_text(''.join('file '+chr(39)+nm+chr(39)+chr(10) for nm in names),'utf-8')
    out=work/'近景切割与门框恢复.mp4'
    if not out.exists():sp.run([ff,'-v','error','-n','-f','concat','-safe','0','-i',j,'-c','copy','-movflags','+faststart',out],check=True)
    proof(out,699,(1920,1080))
if __name__=='__main__':
    encode()
    install()
