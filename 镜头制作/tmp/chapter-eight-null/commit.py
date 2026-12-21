from generate import *
import shutil,re,gzip,xml.etree.ElementTree as ET
from collections import Counter
deliver=wd/'selected'
deliver.mkdir(exist_ok=True)
rows=info('A')
qstart=1281
qpath=media/'第八节_问号变感叹号_与压暗同步消失.mov'
rows.append([edge+qstart,edge+1425,'第八节_延拓疑问_居中大问号.mov','',1])
samples2=[-1,0,150,365,445,510,604,605,666,677,678,679,680,681,784,785,786,787,845,846,921,922,1031,1281,1293,1306,1424]
def chart(k):
    if begin<=k<992:return draw(k)
    return getchart(min(idx(k),1023))
def background_frame(k):
    pic=frozen('A').copy()
    pic.paste(chart(k),(960,0))
    draw_divider(pic,960,60)
    pic.paste(frozen('A').crop((956,0,960,1080)),(956,0))
    return pic
def test():
    for k in range(begin+1,end):
        i,h,t,la=motion(k)
        j,y,u,mu=motion(k-1)
        assert la>mu and .2999999<h<7.700001
        if i==j:
            assert h<y and t>u
        else:
            assert abs(h-7.7)<1e-7
            if k<end-1:
                assert abs(y-.3)<1e-7
                assert abs((la-mu)-tube_step/B**j)<1.e-8
            print(k,y,h,mu,la)
def render():
    test()
    for a,b,nm,_,track in rows:
        dst=deliver/nm
        if track:
            if not dst.exists():
                sp.run([ff,'-v','error','-n','-i',qpath,'-vf','trim=end_frame=24,tpad=stop_mode=clone:stop=120','-an','-c:v','qtrle','-pix_fmt','argb',dst],check=True)
            info0=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams',dst]))['streams'][0]
            assert [info0[k] for k in ('width','height','r_frame_rate','nb_frames','pix_fmt')]==[1920,1080,'60/1','144','argb']
            continue
        if not dst.exists():
            if a-edge in (0,245):shutil.copy2(wd/'A'/nm,dst)
            else:
                with encoder(dst,b-a,crf=13) as enc:
                    for k in range(a-edge,b-edge):
                        im=frame_at(k,'A') if k<begin else background_frame(k)
                        if k in samples2:im.resize((480,270),Image.Resampling.LANCZOS).save(deliver/f'ref{k}.png')
                        enc.write(im.tobytes())
                        if k%80==0:print(k,flush=True)
        proof(dst,b-a,(1920,1080))
    (deliver/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
if __name__=='__main__':render()
