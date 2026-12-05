from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess

import cv2
import imageio_ffmpeg
from PIL import Image, ImageDraw

work = Path(__file__).resolve().parent
left = work.parent / 'rim-video-repair/frames/chapter-five-boost/delivery'
out = work / 'composite'
out.mkdir(exist_ok=True)
for k in range(408):
    name = f'f{k:04}.jpg'
    desk = work / 'delivery' / name
    target = out / name
    t = min(1, k/48)
    edge = round(960*(1-t**3*(10+t*(-15+6*t))))
    if not edge:
        if not target.exists():
            os.link(desk, target)
        continue
    view = Image.new('RGB', (1920,1080))
    with Image.open(left / f'f{291+k:04}.jpg') as scene:
        x = (1920-edge)//2
        view.paste(scene.crop((x,0,x+edge,1080)))
    with Image.open(desk) as paper:
        x = edge//2
        view.paste(paper.crop((x,0,x+1920-edge,1080)),(edge,0))
    line = ImageDraw.Draw(view, 'RGBA')
    line.rectangle((edge-3,0,edge+2,1079), fill=(24,28,33,158))
    line.rectangle((edge-2,0,edge+1,1079), fill='#edf3f5')
    view.save(target,quality=97,subsampling=0)

prior = work / 'prior-composite'
prior.mkdir(exist_ok=True)
for k in range(291):
    name = f'f{k:04}.jpg'
    target = prior / name
    t = min(1, max(0,(k-140)/32))
    width = round(960*t**3*(10+t*(-15+6*t)))
    if not width:
        if not target.exists():
            os.link(work.parent/'chapter-five-desk-turn'/'composite'/name,target)
        continue
    edge = 1920-width
    view = Image.new('RGB',(1920,1080))
    offset = width//2
    with Image.open(left/name) as scene:
        view.paste(scene.crop((offset,0,offset+edge,1080)))
    with Image.open(work/'delivery'/f'prior{k:04}.jpg') as desk:
        view.paste(desk.crop((480,0,480+width,1080)),(edge,0))
    line = ImageDraw.Draw(view,'RGBA')
    line.rectangle((edge-3,0,edge+2,1079),fill=(24,28,33,158))
    line.rectangle((edge-2,0,edge+1,1079),fill='#edf3f5')
    view.save(target,quality=97,subsampling=0)

media_dir = Path('剪辑/视频')
shots = [(out,408,media_dir/'第五节_桌面展开与低空纸面.mp4'),
         (prior,291,media_dir/'门框修复'/'第五节_双门boost与桌面双门缓绕_白线分屏.mp4')]
for frames,count,media in shots:
  assert not media.exists(), media
  with TemporaryDirectory(dir=work) as stage:
    temp = Path(stage) / 'shot.mp4'
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner','-loglevel','error',
        '-framerate','60','-i',str(frames/'f%04d.jpg'),'-frames:v',str(count),'-an',
        '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
        '-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p',
        '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-g','120','-movflags','+faststart',str(temp)],check=True)
    cap=cv2.VideoCapture(str(temp))
    shape=[int(cap.get(i)) for i in (cv2.CAP_PROP_FRAME_COUNT,cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT,cv2.CAP_PROP_FPS)]
    cap.release()
    assert shape==[count,1920,1080,60],shape
    temp.rename(media)
    print(media, shape)
