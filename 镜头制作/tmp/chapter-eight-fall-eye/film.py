from fall import *
from nullview import ff,media,proof,encoder,root,old,paste,ImageDraw
import panels
from 分割线 import draw_divider
from functools import lru_cache
import subprocess as sp,json
source=media/'第八节_延拓疑问_居中大问号.mov'
names=['第八节_回到双门与仰俯分屏.mp4','第八节_双向自由落体至固有时极限.mp4','第八节_延拓问号退场.mov']
rows=[[start,start+release,names[0],'',0],[start,start+24,names[2],'',1],[start+release,start+duration,names[1],'',0]]
samples=[-1,0,7,18,24,40,57,76,90,108,134,144,157,186,192,193,199,244,307,308,311,315,316,350,377,381,427,444,447,448,449]
@lru_cache(1)
def desk():
    return Image.frombytes('RGB',(960,1080),(prev/'raw/chart-1023.rgb').read_bytes())
@lru_cache(1)
def zoom():
    return panels.front(nv.freeze,True).crop((587,15,943,371))
@lru_cache(2)
def params(active):
    hud=Image.new('RGBA',(345,240))
    for i,(text,y) in enumerate([('光速：5 m/s',0),('相机四速：跟随实际位移',32),('频移：开',64),('光路：零测地线',96),('门对：R=2 m',136),('a=0.3 m  h≈0.191 m',168),('双门：静止',208)]):
        hud.alpha_composite(old.prior.line_image(text,(255,157,57) if active and i==1 else (255,255,255)),(0,y))
    return hud
def art(k):
    n=width(k)
    im=Image.new('RGB',(1920,1080))
    im.paste(Image.frombytes('RGB',(n,1080),(raw/f'{k}.rgb').read_bytes()))
    if k<release:
        paste(im,panels.tag(),(13,165))
        paste(im,panels.gravity(),(0,0),1-smooth(k,26,71))
        if k<23:
            fade=1-smooth(k,1,23)
            paste(im,panels.smalltype('T = %.4f s'%nv.optical(nv.freeze),33),(12,398),fade)
            im.paste(zoom(),(587,15),Image.new('L',zoom().size,round(255*fade)))
    else:
        paste(im,params(k<release+30),(13,165))
        paste(im,panels.gravity(),(0,0),smooth(k,release-1,release+14))
        paste(im,panels.smalltype('τ = %.4f s'%((k-release)/60),33),(12,398),smooth(k,release-1,release+12))
    if k<retreat:
        im.paste(desk(),(n,0))
        draw_divider(im,n,60+k,exit_frame=60+retreat)
    if k>=split:draw_divider(im,960,k-split)
    return im
def mark():
    dst=work/names[2]
    if not dst.exists():
        sp.run([ff,'-v','error','-n','-i',source,'-vf','trim=end_frame=24,reverse,setpts=PTS-STARTPTS','-an','-c:v','qtrle','-pix_fmt','argb',dst],check=True)
    data=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams',dst]))['streams'][0]
    assert [data[k] for k in ('width','height','r_frame_rate','nb_frames','pix_fmt')]==[1920,1080,'60/1','24','argb']
    def images(src):
        blob=sp.check_output([ff,'-v','error','-i',src,'-frames:v','24','-vf','crop=340:400:790:306','-pix_fmt','rgba','-f','rawvideo','pipe:1'])
        return np.frombuffer(blob,np.uint8).reshape(24,400,340,4)
    a=images(dst)
    assert np.array_equal(a,images(source)[::-1])
    return a
def proofshot():
    qs=mark()
    sheet=Image.new('RGB',(1440,1080))
    for j,k in enumerate([0,34,80,116,143,193,261,311,377,410,442,449]):
        im=art(k)
        if k<24:
            q=Image.fromarray(qs[k])
            paste(im,q,(790,306))
        sheet.paste(im.resize((480,270),Image.Resampling.LANCZOS),(480*(j%3),270*(j//3)))
    sheet.save(work/'proof.jpg',quality=96,subsampling=0)
def render():
    mark()
    data=np.loadtxt(work/'audit.csv',delimiter=',')
    assert data.shape==(450,10) and (data[:,0]==np.arange(duration)).all()
    assert np.allclose(data[release:,1],np.arange(257)/60) and np.isfinite(data).all()
    assert data[:,5].min()>0 and data[:,7].max()<.001 and data[:,8].min()>0
    print('max error',data[:,7].max(),'D',data[:,8].min(),data[:,9].max())
    for first,last,nm,_,v in rows:
        if v==1:continue
        if not (work/nm).exists():
            with encoder(work/nm,last-first,crf=13) as enc:
                for k in range(first-start,last-start):
                    im=art(k)
                    enc.write(im.tobytes())
                    if k in samples:im.resize((480,270),Image.Resampling.LANCZOS).save(work/f'ref{k}.png')
                    if k%60==0:print(k,flush=True)
        proof(work/nm,last-first,(1920,1080))
    (work/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
if __name__=='__main__':
    if '--render' in sys.argv:render()
    else:proofshot()
