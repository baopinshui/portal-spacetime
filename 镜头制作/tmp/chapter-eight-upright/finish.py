from shotcut import *
import re,shutil,json,subprocess as sp
from functools import lru_cache
names=['第八节_撤出自由落体双门归位_正立.mp4','第八节_零厚门框切开方块_正立.mp4']
rows=[[start,start+252,names[0],'',0],[start+252,start+608,names[1],'',0]]
white=(255,255,255);orange=(255,157,57)
@lru_cache(200)
def ink(s,active):
    return m.old.prior.line_image(s,orange if active else white)
def header(im,k):
    if k<57:paste(im,m.params(False),(13,165))
    else:
        def put(s,y,lit=False):
            paste(im,ink(s,lit),(13,165+y))
        put(f'光速：{lightspeed(k)} m/s',0,73<=k<156)
        put('相机四速：视作静态观者',32,k<87)
        put('频移：开',64);put('光路：零测地线',96)
        put('门对：R=2 m',136)
        a=thickness(k)
        def fmt(v):return f'{v:.3g}' if v>=.0001 or v==0 else f'{v:.7f}'.rstrip('0')
        put('a='+fmt(a)+' m  h'+('≈' if a else '=')+fmt(2*a/pi)+' m',168,263<=k<367)
        put('双门：调整位置与朝向' if 129<=k<243 else '双门：静止',208,129<=k<159 or 243<=k<273)
        if k>=370:put('方块：尘埃',248,k<400)
    if k<55:paste(im,m.panels.gravity(),(0,0),1-e(k,6,55))
@lru_cache(1)
def right():
    return Image.frombytes('RGB',(1920,1080),(last/'slow/rgb/376.rgb').read_bytes()).crop((960,0,1920,1080))
def frame(k):
    w=ncols(k)
    rgb=Image.frombytes('RGB',(w,1080),(raw/f'{k}.rgb').read_bytes())
    im=Image.new('RGB',(1920,1080));im.paste(rgb)
    if k<51:
        im.paste(right(),(w,0))
        strip=im.crop((w-4,0,w+4,96))
        draw_divider(im,w,400+k,exit_frame=451)
        u=1-e(k,0,22)
        if u>0:
            mask=Image.new('L',(8,96));draw=ImageDraw.Draw(mask)
            for i in range(96):draw.line((0,i,7,i),fill=round(255*u*(1-e(i,75,96))))
            im.paste(strip,(w-4,0),mask)
            paste(im,m.tag(state.proper),(740,6),u)
    header(im,k)
    return im
samples=[0,18,44,70,95,120,148,190,231,251,281,312,337,375,410,451,481,505,525,548,578,607]
def scout():
    sheet=Image.new('RGB',(1440,270*((len(samples)+2)//3)))
    for j,k in enumerate(samples):
        im=frame(k)
        sheet.paste(im.resize((480,270)),(j%3*480,j//3*270))
    sheet.save(work/'sheet.jpg',quality=96,subsampling=0)
    print('first',cv2.absdiff(np.asarray(frame(0)),np.asarray(m.compose(376))).mean())
def encode():
    stats=np.loadtxt(raw/'stats.csv',delimiter=',')
    assert np.array_equal(np.sort(stats[:,0]),np.arange(608)) and np.isfinite(stats).all()
    assert stats[:,2].max()<.001 and stats[:,3].min()>0
    assert lightspeed(252)==299792458 and thickness(337)==0.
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
    old=work.parent/'chapter-eight-clean-cut'
    prior=json.loads((old/'edits.json').read_text('utf8'))
    links=[[a,b,v[2],nm] for (a,b,nm,_,_),v in zip(rows,prior)]
    (work/'edits.json').write_text(json.dumps(links,ensure_ascii=False),'utf8')
    src=work.parent/'chapter-eight-clock-orbit'
    r=(src/'relink.jsx').read_text('utf-8-sig').replace(src.as_posix(),work.as_posix())
    r=r[:r.index(' var fgTrack=')]+r[r.index(' if(backup.exists)'):]
    (work/'relink.jsx').write_text(r,'utf-8-sig')
    s=(old/'check.jsx').read_text('utf-8-sig').replace(old.as_posix(),work.as_posix())
    s=re.sub(r'var samples=\[.*?\]','var samples='+str([start+x for x in [-1,0,200,251,252,308,337,350,366,463,505,607]]),s)
    (work/'check.jsx').write_text(s,'utf-8-sig')
    j=work/'join.txt'
    j.write_text(''.join('file '+chr(39)+nm+chr(39)+chr(10) for nm in names),'utf-8')
    out=work/'双门正立与零厚切割.mp4'
    if not out.exists():sp.run([ff,'-v','error','-n','-f','concat','-safe','0','-i',j,'-c','copy','-movflags','+faststart',out],check=True)
    proof(out,608,(1920,1080))
if __name__=='__main__':
    if 'install' in sys.argv:install()
    else:
        scout()
        if 'encode' in sys.argv:encode()
