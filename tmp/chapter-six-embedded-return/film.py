from pathlib import Path
import json, os, re, shutil, subprocess,sys
import cv2
import numpy as np
import imageio_ffmpeg
from PIL import Image, ImageDraw

w=Path(__file__).resolve().parent
c=Path(os.environ['TEMP'])/'portal-ch6-embedded-return'
start=83923
cuts=[(83923,84057,'第六节_俯视纸面转为旋转嵌入孔'),(84057,84348,'第六节_自由相机受扫与门内减速'),(84348,84593,'第六节_门内折返并从A门弹出')]
checks=[0,25,52,75,100,134,193,320,422,505,581,669]
out=c/'composite'
out.mkdir(exist_ok=True)
project=w.parents[1]/'剪辑'

def ease(k,a,b):
    u=max(0,min(1,(k-a)/(b-a)))
    return u**3*(10+u*(-15+6*u))

def compose(k,scout):
    f=f'f{k:04}.jpg'
    right=c/('desk-tail' if k>581 else 'desk-scout' if scout else 'desk')/f
    if k==0:
        return Image.open(c.parent/'portal-ch6-question-glyph/desk/f0555.jpg').convert('RGB')
    im=cv2.imread(str(right))
    width=im.shape[1]
    if k<53:
        original=cv2.imread(str(c/'flat'/f))
        dest=json.loads(right.with_suffix('.jpg.json').read_text())['warp']
        matrix=cv2.getPerspectiveTransform(np.float32([[0,0],[1920,0],[1920,1080],[0,1080]]),np.float32(dest))
        uv=cv2.warpPerspective(original,matrix,(width,1080),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        if k<10: im=uv
        else: im=cv2.addWeighted(uv,1-ease(k,10,52),im,ease(k,10,52),0)
    x=round(960*ease(k,0,75));d0=(width-(1920-x))//2
    right=Image.fromarray(cv2.cvtColor(im[:,d0:d0+1920-x],cv2.COLOR_BGR2RGB))
    frame=Image.new('RGB',(1920,1080));frame.paste(right,(x,0))
    if x:
        leftdir=c/'cache'/('full-tail' if k>581 else 'full')
        with Image.open(leftdir/f) as left:frame.paste(left.crop((960-x,0,960,1080)),(0,0))
        ImageDraw.Draw(frame).rectangle((x-2,0,x+1,1079),fill='#f5f5f0')
    return frame

def preview():
    sheet=Image.new('RGB',(1200,675))
    for i,k in enumerate([0,25,52,100,193,320,422,581,669]):
        im=compose(k,True)
        sheet.paste(im.resize((400,225),Image.Resampling.LANCZOS),(400*(i%3),225*(i//3)))
    sheet.save(c/'scout.jpg',quality=95)

def make():
    tail='--tail' in sys.argv
    for k in range(582 if tail else 0,670):
        f=out/f'f{k:04}.jpg'
        if tail or not f.exists():compose(k,False).save(f,quality=98,subsampling=0)
    for a,b,name in (cuts[-1:] if tail else cuts):
        stage=c/(name+'.mp4')
        target=project/'视频'/stage.name
        if tail and target.exists():
            assert not (w/'before.prproj').exists() and stage.read_bytes()==target.read_bytes()
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-framerate','60','-start_number',str(a-start),'-i',str(out/'f%04d.jpg'),'-frames:v',str(b-a),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','8','-preset','fast','-crf','15','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','120','-movflags','+faststart',str(stage)],check=True)
        video=cv2.VideoCapture(str(stage))
        assert [video.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60];video.release()
        assert tail or not target.exists()
        shutil.copyfile(stage,target)

def scripts():
    old=w.parent/'chapter-six-paper-question'
    s=(old/'append.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    s=s.replace('第六节_偏轴出蓝门与速度对照.mp4','第六节_蓝门出口的问号_白字描边.mp4')
    s=s.replace('a===83102&&b===83367','a===83658&&b===83923').replace('a<83923&&b>83367','a<84593&&b>83923')
    s=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps([[a,b,n+'.mp4'] for a,b,n in cuts],ensure_ascii=False)+';',s)
    (w/'append.jsx').write_text(s,'utf-8-sig')
    p=(old/'proof.jsx').read_text('utf-8-sig').replace('portal-ch6-paper-question',c.name)
    p=re.sub(r'var frames=\[.*?\]', 'var frames='+json.dumps([start+v for v in [-1]+checks]),p)
    (c/'program').mkdir(exist_ok=True);(w/'proof.jsx').write_text(p,'utf-8-sig')

if __name__=='__main__':
    scripts()
    (preview if '--scout' in sys.argv else make)()
