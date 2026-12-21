from pathlib import Path
import sys,json,subprocess as sp
dir9=Path(__file__).resolve().parent
sys.path.insert(0,str(dir9.parent/'chapter-eight-burst'))
import produce as m
from produce import edit,cv2,np,ff,size,still
from PIL import Image,ImageDraw,ImageFont
from contextlib import contextmanager
media=edit.media
alpha=media/'逐帧无损'
lead=media/'第八节_凝胶与钢出射应力跟拍.mp4'
hud=alpha/(lead.stem+'_色标与参数.mov')
next2=alpha/m.next2.name
legacytitle=media/'第八节_胡闹广相闪变传送门_炸墙白字落印.mov'
legacypunct=media/'第八节_问号变感叹号_与压暗同步消失.mov'
begin=144099
a=media/'第九节_凝胶与钢分屏拉远至动态分镜墙.mp4'
b=media/'第九节_分镜墙炸开_引力演示定格转清晰.mp4'
c=alpha/'第九节_核心结论_第五节完整度规.mov'
d=alpha/'第九节_胡闹广相闪变传送门_炸墙白字落印.mov'
e=alpha/'第九节_问号变感叹号_与压暗同步消失.mov'
rows=[(0,0,884,a),(0,884,1286,b),(1,343,683,c),(1,934,1176,d),(2,660,905,e)]
assert all([m.anchor-m.edit.start==898,m.inFrame-m.edit.start==884,edit.speech-edit.start==1228,edit.count==1286,m.stamp==36])
def put(plan):
    (dir9/'plan.json').write_text(json.dumps([(v,begin+x,begin+y,file.as_posix()) for v,x,y,file in plan],ensure_ascii=False),'utf8')
put(rows)
def tmp(f):return dir9/('work-'+f.name)
def transcode(source,out):
    if out.exists():return
    sp.run([ff,'-v','error','-y','-i',source,'-an','-vf','setsar=1','-c:v','qtrle','-g','1','-pix_fmt','argb','-threads','1','-video_track_timescale','60000','-movflags','+faststart',tmp(out)],check=True)
    tmp(out).rename(out)
@contextmanager
def output(path,n,transparent=False):
    codec=['-vf','setsar=1','-an','-c:v','qtrle','-pix_fmt','argb','-threads','1','-g','1','-video_track_timescale','60000'] if transparent else ['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1','-an','-pix_fmt','yuv420p','-c:v','libx264','-preset','fast','-crf','11','-g','60','-threads','6','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709']
    assert not path.exists()
    with sp.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','bgra' if transparent else 'bgr24','-s','1920x1080','-framerate','60','-i','pipe:0','-filter_threads','2',*codec,'-movflags','+faststart',tmp(path)],stdin=sp.PIPE) as proc:
        try:yield proc.stdin
        finally:proc.stdin.close()
        assert proc.wait()==0
    assert int(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',tmp(path)]))==n
    tmp(path).rename(path)

def make_title(suffix,section_name='第九节'):
    x0,y0=360,180
    im=Image.new('L',(1250*2,690*2));draw=ImageDraw.Draw(im)
    section=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',350)
    main=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',452)
    for face,full,txt,cy in [(section,'第八节',section_name,304),(main,'胡闹传送门','胡闹'+suffix,671)]:
        l,t,r,bot=face.getbbox(full)
        pos=(round((989-x0)*2-(l+r)/2), round((cy-y0)*2-(t+bot)/2))
        draw.text(pos,txt,font=face,fill=255)
    return edit.text_layer(im.resize((1250,690),Image.Resampling.LANCZOS),x0,y0,1)
def index(i):
    # Original burst cut plays the initial 37 frames, then removes 25 frames of the hold.
    return edit.title+11+i+(25 if i>=37 else 0)
def title_track():
    words=('广相','','传送门')
    choices={s:make_title(s) for s in words}
    with output(d,242,True) as stream:
        for i in range(242):
            stream.write(edit.titles(index(i),choices).data)
    old=edit.decode(legacytitle,0,242,size,True)
    new=edit.decode(d,0,242,size,True)
    diffs=[]
    for i,(o,x) in enumerate(zip(old,new)):
        if i>=5:
            assert np.array_equal(x[440:,:,:],o[440:,:,:]),(i,'main title difference')
        diffs.append(cv2.countNonZero(cv2.absdiff(o[:,:,3],x[:,:,3])))
    assert next(new,None) is None
    print('title alpha changed pixels',min(diffs),max(diffs),flush=True)
if __name__=='__main__':
    if 'title' in sys.argv:
        title_track()
    if 'overlays' in sys.argv:
        for src,out in [(legacypunct,e),(media/edit.core,c)]:
            print(src,'->',out,flush=True)
            transcode(src,out)
            print('all-intra',out.stat().st_size,flush=True)
