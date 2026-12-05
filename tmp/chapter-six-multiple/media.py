from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,os,re,shutil,sys,subprocess
import numpy as np,cv2,imageio_ffmpeg
from PIL import Image,ImageDraw
w=Path(__file__).resolve().parent;root=w.parents[1];cuts=json.loads((w/'cuts.json').read_text('utf8'))
prev=Path(os.environ['TEMP'])/'portal-ch6-light-approach/composite/f0885.jpg'
start=cuts[0][0];out=w/'composite';out.mkdir(exist_ok=True);prog=w/'program';prog.mkdir(exist_ok=True)
checks=[-1,0,45,89,93,94,95,132,133,170,240,294,316,317,362,385,410,425,450]
def image(path):
    with Image.open(path) as im:return im.convert('RGB')
def compose(k):
    f=f'f{k:04d}.jpg'
    if k==0:shutil.copyfile(prev,out/f);return
    im=Image.new('RGB',(1920,1080));im.paste(image(w/'cache/thin'/f),(0,0));im.paste(image(w/'paper'/f),(960,0))
    ImageDraw.Draw(im).rectangle((958,0,961,1079),fill='#f5f5f0');im.save(out/f,quality=98,subsampling=0)
def ff(*args):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)
def media():
    with ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(compose,range(451)))
    for a,b,n in cuts:
        target=root/'剪辑/视频'/n
        assert not target.exists()
        stage=w/n
        ff('-framerate',60,'-start_number',a-start,'-i',out/'f%04d.jpg','-frames:v',b-a,'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads',8,'-preset','fast','-crf',16,'-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g',120,'-movflags','+faststart',stage)
        reader=cv2.VideoCapture(str(stage));assert [reader.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60];reader.release()
        stage.replace(target)
    p=w.parent/'chapter-six-light-approach/proof.jsx';s=p.read_text('utf-8-sig')
    s=s.replace('C:/Users/bcy00/AppData/Local/Temp/portal-ch6-light-approach/program',prog.as_posix())
    s=re.sub(r'var frames=\[.*?\]','var frames='+json.dumps([start+k for k in checks]),s);(w/'proof.jsx').write_text(s,'utf-8-sig')
def preview():
    playlist=w/'preview.ffconcat';playlist.write_text('ffconcat version 1.0\n'+''.join("file '"+(root/'剪辑/视频'/n).as_posix()+"'\n" for a,b,n in cuts),'utf8')
    ff('-f','concat','-safe',0,'-i',playlist,'-vf','scale=1280:720','-c:v','libx264','-crf',19,'-threads',6,'-preset','fast','-movflags','+faststart',w/'薄门一至六次反射.mp4')
def verify():
    import gzip,xml.etree.ElementTree as E
    ns=dict(gzip=gzip,E=E,Image=Image,np=np)
    src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8');exec(src[src.index('def track_rows'):src.index('before=w/')],ns)
    project=root/'剪辑/传送门.prproj';rows=ns['track_rows'](project)
    for a,b,n in cuts:rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
    assert rows==ns['track_rows'](w/'before.prproj')
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'));from captions import captions
    assert captions(project)==captions(w/'before.prproj')
    errs=[]
    for k in checks:
        path=prog/f'pr-{start+k}.png';ref=prev if k<0 else out/f'f{k:04d}.jpg'
        d=np.abs(ns['rgb'](path)-ns['rgb'](ref)).mean();assert d<5,(k,d);errs.append(d)
    print('Native Premiere checks',len(errs),'max RGB error',round(max(errs),3))
    sheet=Image.new('RGB',(1280,720))
    for i,k in enumerate([170,294,385,450]):
        im=image(prog/f'pr-{start+k}.png').resize((640,360),Image.Resampling.LANCZOS);sheet.paste(im,((i%2)*640,i//2*360))
    sheet.save(w/'薄门反射实帧.jpg',quality=95)
if __name__=='__main__':{'media':media,'preview':preview,'verify':verify}[sys.argv[1]]()
