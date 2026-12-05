from pathlib import Path
import json, os, re, shutil, subprocess, sys
import cv2
import numpy as np
import imageio_ffmpeg
from PIL import Image,ImageDraw

w=Path(__file__).resolve().parent
base=w.parent/'chapter-six-embedded-return'
sys.path.insert(0,str(base))
from film import cuts,project,start,ease
c=Path(os.environ['TEMP'])/'portal-ch6-uniform-return'
prev=c.parent/'portal-ch6-embedded-return'
flat=c.parent/'portal-ch6-blue-mosaic/desk'
names=[n+'_匀速时间.mp4' for a,b,n in cuts]
checks=sorted(set([0,24,52,75,120,192,278,279,280,365,405,425,505,541,542,543,625,669]+list(range(582,605))))

def setup():
    (c/'program').mkdir(exist_ok=True)
    r=(base/'desk.cjs').read_text('utf8')
    r=r.replace("path.join(cache,'desk.html')","path.join("+json.dumps(str(prev))+",'desk.html')")
    r=r.replace("path.join(dir,'right.js')","path.resolve(dir,'../chapter-six-embedded-return/right.js')")
    (w/'desk.cjs').write_text(r.replace(prev.name,c.name,1),'utf8')
    helper=w.parent/'chapter-six-surface-camera'
    s=(helper/'relink.jsx').read_text('utf-8-sig').replace(helper.name,w.name)
    (w/'relink.jsx').write_text(s,'utf-8-sig')
    before=[row[3] for row in json.loads((helper/'edits.json').read_text('utf8'))]
    before[0]=json.loads((w.parent/'chapter-six-blue-mosaic/edits.json').read_text('utf8'))[-1][3]
    edits=[[a,b,old,new] for (a,b,_),old,new in zip(cuts,before,names)]
    (w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
    s=(base/'proof.jsx').read_text('utf-8-sig').replace(prev.name,c.name)
    s=re.sub(r'var frames=\[.*?\]','var frames='+json.dumps([start+k for k in checks]),s)
    (w/'proof.jsx').write_text(s,'utf-8-sig')

def compose(k):
    f=f'f{k:04}.jpg'
    if not k:return Image.open(flat/'f0555.jpg').convert('RGB')
    right=c/'desk'/f
    with Image.open(right) as src:
        tile=src.convert('RGB')
    if k<52:
        points=json.loads(right.with_suffix('.jpg.json').read_text())['warp']
        homography=cv2.getPerspectiveTransform(np.float32([[0,0],[1920,0],[1920,1080],[0,1080]]),np.float32(points))
        with Image.open(flat/f'f{k+555:04}.jpg') as src:
            paper=cv2.warpPerspective(np.asarray(src),homography,tile.size,flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        a=ease(k,10,52);tile=Image.fromarray(cv2.addWeighted(paper,1-a,np.asarray(tile),a,0))
    edge=round(960*ease(k,0,75));offset=(tile.width-(1920-edge))//2
    frame=Image.new('RGB',(1920,1080));frame.paste(tile.crop((offset,0,offset+1920-edge,1080)),(edge,0))
    if edge:
        with Image.open(c/'cache/full'/f) as left:frame.paste(left.crop((960-edge,0,960,1080)),(0,0))
        ImageDraw.Draw(frame).rectangle((edge-2,0,edge+1,1079),fill='#f5f5f0')
    return frame

def media():
    out=c/'composite';out.mkdir(exist_ok=True)
    for k in range(670):
        dest=out/f'f{k:04}.jpg'
        if not dest.exists():compose(k).save(dest,quality=98,subsampling=0)
    for (a,b,_),name in zip(cuts,names):
        target=project/'视频'/name
        assert not target.exists()
        stage=c/name
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-start_number',str(a-start),'-i',str(out/'f%04d.jpg'),'-frames:v',str(b-a),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','8','-preset','fast','-crf','15','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','120','-movflags','+faststart',str(stage)],check=True)
        v=cv2.VideoCapture(str(stage));assert [v.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60];v.release()
        shutil.copyfile(stage,target)

def preview():
    playlist=c/'preview.ffconcat'
    playlist.write_text('ffconcat version 1.0\n'+''.join("file '"+n+"'\n" for n in names),'utf8')
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','concat','-safe','0','-i',str(playlist),'-vf','scale=1280:720','-c:v','libx264','-threads','6','-crf','19','-preset','fast','-movflags','+faststart',str(w/'匀速折返.mp4')],check=True)

if __name__=='__main__':
    {'setup':setup,'media':media,'preview':preview}[sys.argv[1]]()
