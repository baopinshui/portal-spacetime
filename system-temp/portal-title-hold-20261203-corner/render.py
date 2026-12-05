from pathlib import Path
import subprocess,math,os
import imageio_ffmpeg
import numpy as np
import cv2
from PIL import Image
ff=imageio_ffmpeg.get_ffmpeg_exe()
work=Path(r'C:/Users/bcy00/AppData/Local/Temp/portal-title-hold-20261203-corner')
video=Path('剪辑/视频')
target=video/'片名_方块撞镜与蓝色收进门洞_70帧停留_净角.mov'
stage=work/'title-260.mov'
# Use the original card's exact typography, scrim, exit and camera projection.
template=Path('tmp/title-cards/cards.py').read_text(encoding='utf-8')
exec(template[:template.index('p=project(439')],globals())
solid=subprocess.check_output([ff,'-v','error','-ss',str(237/60),'-i',str(video/'静态相机跟拍_B门吞入_A门出射与碰撞_v3.3无雾.mp4'),'-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','pipe:1'])
blue=Image.frombytes('RGB',(1920,1080),solid).convert('RGBA')
assert np.asarray(blue)[:,:,1].max()<30, "原帧尚未完全遮挡背景"
letters(blue,main,1)
base=np.asarray(blue)
card=np.asarray(red(60))
# Float calculation for the thirty shrinking frames. Composite in straight alpha for Premiere.
alpha=card[:,:,3:4].astype(np.float32)/255
premul=card[:,:,:3].astype(np.float32)*alpha
opaque=base[:,:,:3].astype(np.float32)
enc=subprocess.Popen([ff,'-y','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s','1920x1080','-framerate','60','-i','pipe:0','-an','-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le','-threads','6',str(stage)],stdin=subprocess.PIPE)
staticblue=blue.tobytes();staticcard=card.tobytes()
for i in range(260):
    k=i-60
    if i<70: data=staticblue
    elif i<100:
        pts=project(239+k)
        center=(pts.min(axis=0)+pts.max(axis=0))/2
        scale=math.exp(math.log(14)*(1-ease((k-9)/24)))*.985
        pts=center+(pts-center)*scale
        mask=np.zeros((1080,1920),np.uint8)
        cv2.fillConvexPoly(mask,np.rint(pts*16).astype(np.int32),255,cv2.LINE_AA,shift=4)
        m=mask[:,:,None].astype(np.float32)/255*(1-ease((k-33)/7))
        a=m+(1-m)*alpha
        rgb=(m*opaque+(1-m)*premul)/a
        data=np.concatenate((np.clip(rgb+.5,0,255).astype(np.uint8),np.clip(a*255+.5,0,255).astype(np.uint8)),axis=2).tobytes()
    elif k<=181: data=staticcard
    else: data=red(k).tobytes()
    enc.stdin.write(data)
enc.stdin.close()
if enc.wait(): raise RuntimeError('ProRes encoder')
cap=cv2.VideoCapture(str(stage))
assert int(cap.get(cv2.CAP_PROP_FRAME_COUNT))==260 and cap.get(cv2.CAP_PROP_FPS)==60
assert (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))==(1920,1080)
cap.release()
import shutil
assert not target.exists()
interim=target.with_name(target.stem+'.staged.mov')
shutil.copyfile(stage,interim);os.replace(interim,target)
print(target, target.stat().st_size)

