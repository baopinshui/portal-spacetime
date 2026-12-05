from pathlib import Path
import subprocess
import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image

work = Path(__file__).resolve().parent
orig = work.parent / 'classic-sweep-pillar' / 'delivery'
media = work.parents[1] / '剪辑' / '视频'
ff = [imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-y', '-framerate', '60']
for n, old in [(0,603),(72,639)]:
    a,b=(np.asarray(Image.open(p)).astype(np.int16) for p in (work/'picture'/f'f{n:03}.jpg',orig/f'f{old:04}.jpg'))
    mae=np.abs(a-b).mean()
    assert mae < .5,(n,mae)
    print('Scene endpoint', n, 'RGB delta', mae)
for folder,ext,output,frames,params in [
    ('picture','jpg','第四节_三种出射_渐慢至静止.mp4',108,[
        '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1,tpad=stop_mode=clone:stop=35',
        '-c:v','libx264','-preset','fast','-crf','15','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709',
        '-color_primaries','bt709','-color_trc','bt709']),
    ('mark','png','第四节_三种出射_白色描边问号.mov',71,[
        '-vf','format=argb,tpad=stop_mode=clone:stop=32','-c:v','qtrle','-pix_fmt','argb'])]:
    stage = work / output
    subprocess.run(ff+['-i',str(work/folder/f'f%03d.{ext}'),'-frames:v',str(frames),'-an']+
                   params+['-movflags','+faststart',str(stage)],check=True)
    cap=cv2.VideoCapture(str(stage))
    values=[round(cap.get(i)) for i in [cv2.CAP_PROP_FRAME_COUNT,cv2.CAP_PROP_FPS,cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT]]
    cap.release()
    assert values==[frames,60,1920,1080], values
    stage.replace(media/output)
    print(output,values)
