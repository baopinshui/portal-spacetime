from pathlib import Path
import os, sys, json, shutil, re, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
import cv2, numpy as np
import imageio_ffmpeg

w=Path(__file__).resolve().parent
root=w.parents[1]
base=w.parent/'chapter-six-light-approach'
stage=Path(os.environ['TEMP'])/'portal-ch6-marker-occlusion'
old=stage.parent/'portal-ch6-light-approach'
stage.mkdir(exist_ok=True)
start=84593
lo,hi,name=json.loads((base/'cuts.json').read_text('utf8'))[1]
revision=name[:-4]+'_隐藏近侧标记球.mp4'
keys=[212,213,260,340,406,449,465,468,475,485,500,541,581,582,685]
def setup():
    scene=(old/'scene.html').read_text('utf8')
    needle='for(const p of [[e+.22*S,0,0],[-e-.22*S,0,0],[0,e+.35*S,0]]){'
    assert scene.count(needle)==1
    (stage/'scene.html').write_text(scene.replace(needle,needle+'\n      if(i===0 && p[0]>0)continue;'),'utf8')
    shutil.copyfile(old/'left.cjs',stage/'left.cjs')
    template=(w.parent/'chapter-six-surface-camera/relink.jsx').read_text('utf-8-sig')
    (w/'relink.jsx').write_text(template.replace('chapter-six-surface-camera',w.name),'utf-8-sig')
    (w/'edits.json').write_text(json.dumps([[lo,hi,name,revision]],ensure_ascii=False),'utf8')
    (stage/'program').mkdir(exist_ok=True)
    proof=(base/'proof.jsx').read_text('utf-8-sig').replace(old.name,stage.name)
    proof=re.sub(r'var frames=\[.*?\]','var frames='+json.dumps([start+k for k in keys]),proof)
    (w/'proof.jsx').write_text(proof,'utf-8-sig')
def left(render_frames):
    subprocess.run(['node',stage/'left.cjs','full','--resume','--frames='+','.join(map(str,render_frames))],check=True)
def scout():
    left([i for i in keys if lo-start<=i<hi-start])
    ks=[213,340,465,468,475,500,581]
    table=Image.new('RGB',(200*len(ks),2*225))
    for i,k in enumerate(ks):
        f=f'f{k:04d}.jpg'
        for j,src in enumerate([old,stage]):
            with Image.open(src/'cache/full'/f) as im:table.paste(im.resize((200,225),Image.Resampling.LANCZOS),(200*i,225*j))
    table.save(stage/'compare.jpg',quality=94)
def render():
    left(range(lo-start,hi-start))
    out=stage/'composite';out.mkdir(exist_ok=True)
    def composite(k):
        f=f'f{k:04}.jpg'
        with Image.open(stage/'cache/full'/f) as eye,Image.open(old/'paper'/f) as paper:
            im=Image.new('RGB',(1920,1080));im.paste(eye,(0,0));im.paste(paper,(960,0))
            ImageDraw.Draw(im).rectangle((958,0,961,1079),fill='#f5f5f0');im.save(out/f,quality=98,subsampling=0)
    with ThreadPoolExecutor(max_workers=5) as pool:list(pool.map(composite,range(lo-start,hi-start)))
    encode()
def encode():
    dest=stage/revision;out=stage/'composite'
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-start_number',str(lo-start),'-i',str(out/'f%04d.jpg'),'-frames:v',str(hi-lo),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-preset','slow','-threads','8','-crf','17.5','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','120','-movflags','+faststart',str(dest)],check=True)
    v=cv2.VideoCapture(str(dest));assert [v.get(i) for i in (7,3,4,5)]==[hi-lo,1920,1080,60];v.release()
    target=root/'剪辑/视频'/revision
    assert not target.exists() and shutil.disk_usage(target.parent).free>dest.stat().st_size+1_200_000
    shutil.copyfile(dest,target)
    print('copied',dest.stat().st_size)
def verify():
    for k in keys:
        source=stage if lo-start<=k<hi-start else old
        def rgb(path):
            return np.asarray(Image.open(path).convert('RGB').crop((0,0,1920,925)).resize((480,231)),float)
        screenshot=stage/'program'/f'pr-{start+k}.png'
        err=abs(rgb(source/'composite'/f'f{k:04d}.jpg')-rgb(screenshot)).mean()
        assert err<4,(k,err)
    f=stage/'program'/f'pr-{start+468}.png'
    Image.open(f).convert('RGB').resize((1280,720),Image.Resampling.LANCZOS).save(w/'23分37秒41帧.jpg',quality=95)
    import gzip, xml.etree.ElementTree as E
    src=(w.parent/'chapter-six-intuition/verify.py').read_text('utf8')
    ns={'gzip':gzip,'E':E};exec(src[src.index('def track_rows'):src.index('def rgb')],ns)
    project=root/'剪辑/传送门.prproj'
    assert ns['track_rows'](project)==ns['track_rows'](w/'before.prproj')
    sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
    from captions import captions
    assert captions(project)==captions(w/'before.prproj')
    print('Verified',len(keys),'Premiere frames across both cuts.')
def preview():
    cuts=json.loads((base/'cuts.json').read_text('utf8'))
    sources=[(root/'剪辑/视频'/(revision if n==name else n)).as_posix() for a,b,n in cuts]
    listing=stage/'preview.ffconcat'
    listing.write_text('ffconcat version 1.0\n'+''.join("file '"+p+"'\n" for p in sources),'utf8')
    output=stage/'棋盘球反射分屏.mp4'
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(listing),'-vf','scale=1280:720','-c:v','libx264','-threads','6','-crf','23','-preset','slow','-movflags','+faststart',str(output)],check=True)
    v=cv2.VideoCapture(str(output));assert [v.get(i) for i in (7,3,4,5)]==[886,1280,720,60];v.release()
    shutil.copyfile(output,base/output.name)
if __name__=='__main__':
    {'setup':setup,'scout':scout,'render':render,'encode':encode,'verify':verify,'preview':preview}[sys.argv[1]]()
