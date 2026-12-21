import json,os,re,shutil,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2,imageio_ffmpeg
import numpy as np
from PIL import Image,ImageDraw

w=Path(__file__).resolve().parent
root=w.parents[1]
c=Path(os.environ['TEMP'])/'portal-ch6-light-approach'
old=c.parent/'portal-ch6-matched-return'
out=c/'composite';out.mkdir(exist_ok=True)
program=c/'program';program.mkdir(exist_ok=True)
cuts=json.loads((w/'cuts.json').read_text('utf8'));start=cuts[0][0]
checks=[-1,0,51,89,108,212,213,315,428,446,460,477,499,581,582,685,740,817,850,885]
def img(path):
    with Image.open(path) as original:return original.convert('RGB')
def composite(k):
    f=f'f{k:04d}.jpg'
    if k==0:
        shutil.copyfile(old/'composite/f0669.jpg',out/f)
        return
    if k<109:
        right=img(c/'up'/f)
        if k>=68:
            u=(k-68)/41.;s=u**3*(10+u*(-15+6*u))
            right=Image.blend(right,img(c/'paper'/f),s)
    else:right=img(c/'paper'/f)
    im=Image.new('RGB',(1920,1080));im.paste(img(c/'cache/full'/f),(0,0));im.paste(right,(960,0))
    ImageDraw.Draw(im).rectangle((958,0,961,1079),fill='#f5f5f0')
    im.save(out/f,quality=98,subsampling=0)
def run(*args):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)
def media():
    with ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(composite,range(886)))
    for a,b,name in cuts:
        target=c/name
        run('-framerate',60,'-start_number',a-start,'-i',out/'f%04d.jpg','-frames:v',b-a,'-an','-vf',
            'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
            '-c:v','libx264','-threads',8,'-preset','fast','-crf',16,'-pix_fmt','yuv420p','-color_range','tv',
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g',120,'-movflags','+faststart',target)
        reader=cv2.VideoCapture(str(target))
        assert [reader.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60]
        reader.release();print(name,target.stat().st_size,flush=True)
    folder=root/'剪辑/视频'
    assert sum((c/n).stat().st_size for a,b,n in cuts)+3_000_000<shutil.disk_usage(folder).free
    assert not any((folder/n).exists() for a,b,n in cuts)
    for a,b,n in cuts:shutil.copyfile(c/n,folder/n)
    src=(w.parent/'chapter-six-matched-return/proof.jsx').read_text('utf-8-sig').replace(old.name,c.name)
    src=re.sub(r'var frames=\[.*?\]', 'var frames='+json.dumps([start+k for k in checks]),src)
    (w/'proof.jsx').write_text(src,'utf-8-sig')
def verify():
    src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    import gzip,xml.etree.ElementTree as E
    ns=dict(E=E,gzip=gzip,np=np,Image=Image)
    exec(src[src.index('def track_rows'):src.index('before=w/')],ns)
    rows=ns['track_rows'](root/'剪辑/传送门.prproj')
    for a,b,_ in cuts:rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
    assert rows==ns['track_rows'](w/'before.prproj')
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    after=captions(root/'剪辑/传送门.prproj')
    assert after==captions(w/'before.prproj')
    assert [(a,b) for a,b,_ in after if start<=a<85479]==[(a,b) for a,b,_ in cuts]
    errors=[]
    for k in checks:
        path=program/f'pr-{start+k}.png'
        expected=out/f'f{k:04d}.jpg' if k>=0 else old/'composite/f0669.jpg'
        err=abs(ns['rgb'](path)-ns['rgb'](expected)).mean()
        errors.append(err)
        assert err<5.5,(k,err)
    print(len(checks),'Premiere frames checked; worst mean RGB error',max(errors),'of 255;',len(after),'caption intervals unchanged')
def preview():
    playlist=c/'preview.ffconcat'
    playlist.write_text('ffconcat version 1.0\n'+''.join("file '"+n+"'\n" for a,b,n in cuts),'utf8')
    stage=c/'棋盘球反射分屏.mp4'
    run('-f','concat','-safe','0','-i',playlist,'-vf','scale=1280:720','-c:v','libx264','-threads',6,'-crf',19,'-preset','fast','-movflags','+faststart',stage)
    if stage.stat().st_size+2_000_000<shutil.disk_usage(w).free:shutil.copyfile(stage,w/stage.name)
if __name__=='__main__':{'media':media,'verify':verify,'preview':preview}[sys.argv[1]]()
