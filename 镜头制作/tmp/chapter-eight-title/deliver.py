from film import *
from collections import Counter
import shutil
from PIL import Image,ImageDraw

project=media.parent/'传送门.prproj'
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
outname='第八节_回顾与胡闹传送门_预览.mp4'
public=w.parents[1]/'视频输出'/outname

def tc(k):
    cs=round(k/60*100)
    return f'0:{cs//6000:02d}:{cs//100%60:02d}.{cs%100:02d}'
def verify_stream(file,n):
    data=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-select_streams','v:0','-show_entries',
        'stream=width,height,avg_frame_rate,nb_frames','-of','json',file]))['streams'][0]
    assert [data[k] for k in ('width','height','avg_frame_rate','nb_frames')]==[1920,1080,'60/1',str(n)],(file,data,n)
def preview(output=None):
    output=w/outname if output is None else output
    for a,b,name,v in edits:verify_stream(w/name,b-a)
    script=(w.parent/'chapter-seven-potential/dialogue.ass').read_text('utf-8-sig').split('Dialogue:')[0]
    cues=[(a,b,t) for a,b,t in captions(project) if a<end and b>start]
    assert [a for a,b,t in cues]==[start,metric,question,speech]
    script+=''.join(f'Dialogue: 0,{tc(max(a,start)-start)},{tc(min(b,end)-start)},Film,,0,0,0,,{t}\n' for a,b,t in cues)
    (w/'dialogue.ass').write_text(script,'utf-8-sig')
    args=[ff,'-v','error','-y']
    for a,b,name,v in edits:args+=['-threads','2','-i',w/name]
    filt='[0:v]settb=1/60,setpts=N[v0];'
    for j,(a,b,name,v) in enumerate(edits[1:],1):
        filt+=(f'[{j}:v]settb=1/60,setpts=N+{a-start}[fg{j}];'
               f'[v{j-1}][fg{j}]overlay=eof_action=pass:enable=between(n\\,{a-start}\\,{b-start-1})[v{j}];')
    filt+='[v3]ass=dialogue.ass[out]'
    sp.run(args+['-filter_complex_threads','3','-filter_complex',filt,'-map','[out]','-frames:v',str(count),
                 '-an','-c:v','libx264','-crf','15','-preset','fast','-threads','5','-pix_fmt','yuv420p','-r','60',
                 '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                 '-movflags','+faststart',output],cwd=w,check=True)
    verify_stream(output,count)

samples=[0,95,320,500,740,840,950,1060,1224,1285]
def sheet():
    page=Image.new('RGB',(1080,5*202),(18,18,18))
    for i,k in enumerate(samples):
        pic=next(decode(w/outname,k,1,(360,202)))
        idx=i if i<9 else 10
        page.paste(Image.fromarray(pic[:,:,::-1]),(idx%3*360,idx//3*202))
    page.crop((0,0,1080,808)).save(w/'分镜打样.jpg',quality=93)

def setup():
    for a,b,name,tr in edits:
        if not (media/name).exists():os.link(w/name,media/name)
        assert os.path.samefile(w/name,media/name)
    rows=[[a,b,name,v] for a,b,name,v in edits]
    q=(w/'install-template.jsx').read_text('utf8').replace('/*ROWS*/',json.dumps(rows,ensure_ascii=False))
    (w/'insert.jsx').write_text(q,'utf-8-sig')
def verify():
    sys.path.insert(0,str(w.parent/'chapter-seven-gravity-orbit'))
    from verify import contents,video_row
    backup=w/'编辑前.prproj'
    pre=contents(backup);live=contents(project)
    assert live-pre==Counter(video_row(v,a,b,name) for a,b,name,v in edits) and not pre-live
    assert captions(backup)==captions(project)
    dif=[]
    for k in (0,500,740,1060,1285):
        shot=cv2.imdecode(np.fromfile(w/f'live-{k}.png',np.uint8),cv2.IMREAD_COLOR)
        shot=cv2.resize(shot[:940],(480,235),interpolation=cv2.INTER_AREA)
        preview=next(decode(w/outname,k,1,(480,270)))[:235]
        d=cv2.absdiff(shot,preview).mean();assert d<6,(k,d)
        dif.append(round(float(d),2))
    if not public.exists():os.link(w/outname,public)
    assert os.path.samefile(w/outname,public)
    print('native frames and all timeline tracks verified',dif)

if __name__=='__main__':
    for arg in sys.argv[1:]:{'preview':preview,'sheet':sheet,'setup':setup,'verify':verify}[arg]()
