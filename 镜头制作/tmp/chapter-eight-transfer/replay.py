from pathlib import Path
import os,sys,subprocess as sp,json,cv2,numpy as np
from contextlib import contextmanager
from PIL import Image
here=Path(__file__).resolve().parent
tmp=here.parent
sys.path.insert(0,str(tmp/'chapter-eight-comoving-desk'))
from prepare import ff,media,root
cv2.setNumThreads(4)
start,change,turn,end=130033,130167,130471,130697
n=99073-98492
bg='第八节_双钟虚化叠至低光速双门.mp4'
fg='第八节_纯法向平动加速推导原镜回放.mp4'
rows=[[start,end,bg,'',0],[start,start+n,fg,'',1]]
preview=here/'第八节_平动加速门推导回放预览.mp4'
export=here/'export'
export.mkdir(exist_ok=True)
def smooth(k,a,b):
    t=max(0.,min(1.,(k-a)/(b-a)))
    return t**3*(10+t*(-15+6*t))
def fade(k):return smooth(k,0,40)*(1-smooth(k,520,580))
def proof(file,N,size):
    data=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-show_streams',file]))
    v,=data['streams']
    assert [v[k] for k in ('width','height','r_frame_rate','nb_frames','color_space','pix_fmt')]==[*size,'60/1',str(N),'bt709','yuv420p'],v
    print(file.name,N,size,file.stat().st_size,flush=True)
@contextmanager
def encoder(file,count,size=(1920,1080),crf=13):
    path=file.with_suffix('.pending.mp4')
    args=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{size[0]}x{size[1]}','-r','60','-i','pipe:0','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1','-an','-c:v','libx264','-crf',str(crf),'-preset','fast','-threads','6','-g','60','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv','-movflags','+faststart',path]
    with sp.Popen(args,stdin=sp.PIPE) as p:
        yield p.stdin
        p.stdin.close()
        assert p.wait()==0
    proof(path,count,size)
    assert not file.exists()
    path.rename(file)
def stream(file,first,count,size=(1920,1080),alpha=False,crop=False):
    vf=['-vf','crop=1920:260:0:0'] if crop else [] if alpha else ['-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc']
    args=[ff,'-v','error','-xerror','-threads','3','-ss',str(first/60),'-i',file,'-frames:v',str(count),*vf,'-an','-pix_fmt','rgba' if alpha else 'rgb24','-f','rawvideo','pipe:1']
    shape=(size[1],size[0],4 if alpha else 3)
    with sp.Popen(args,stdout=sp.PIPE) as p:
        for i in range(count):
            yield np.frombuffer(p.stdout.read(int(np.prod(shape))),np.uint8).reshape(shape)
        assert not p.stdout.read(1) and p.wait()==0
def overlay(rgb,layer,xy=(0,0)):
    x,y=xy;h,w=layer.shape[:2]
    part=rgb[y:y+h,x:x+w]
    # Premiere's linear compositing for the Rec.709 timeline
    a=layer[:,:,3:]/255.
    part[:]=np.rint((linear[part]*(1-a)+linear[layer[:,:,:3]]*a)**(1/2.4))
linear=np.arange(256,dtype=float)**2.4
def replay(first=0,count=n):
    base=stream(media/'第六节_薄门的纯法向平动加速_修正求交.mp4',first,count)
    param=stream(next((media/'v3.3场景参数').glob('098492_*d5b105e2.mov')),first,count,(600,460),True)
    eq=stream(media/'第六节_同步翻转与法向加速推导_上移.mov',1138+first,count,(1920,260),True,True)
    for i,(src,label,form) in enumerate(zip(base,param,eq),first):
        rgb=src.copy()
        x,y,w,h=cv2.boundingRect(label[:,:,3].copy())
        overlay(rgb,label[y:y+h,x:x+w],(x,y+156))
        overlay(rgb,form)
        path=here/f'pr-{98492+i}.png'
        if path.exists():
            reference=np.asarray(Image.open(path).convert('RGB'))
            d=cv2.absdiff(rgb,reference)
            scores=[d[:930].mean(),d[:262].mean(),d[165:370,:270].mean()]
            print(i,'against PR original',np.round(scores,2),flush=True)
            assert max(scores)<4
        small=cv2.resize(rgb,(1540,866),interpolation=cv2.INTER_LANCZOS4)
        yield cv2.copyMakeBorder(small,3,3,3,3,cv2.BORDER_CONSTANT,value=(255,255,255))
    for pipe in (param,eq):assert next(pipe,None) is None
if __name__=='__main__':
    if '--look' in sys.argv:
        sheet=Image.new('RGB',(1546,872))
        for j,k in enumerate([70,186,240,398]):
            img=Image.fromarray(list(replay(k,1))[0])
            sheet.paste(img.resize((773,436),Image.Resampling.LANCZOS),(773*(j%2),436*(j//2)))
        sheet.save(here/'look.jpg',quality=94)
    else:
        with encoder(export/fg,n,(1546,872),12) as f:
            for a in replay():f.write(a)
