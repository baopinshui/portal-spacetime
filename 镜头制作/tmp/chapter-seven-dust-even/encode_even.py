from pathlib import Path
import sys,subprocess
import cv2,imageio_ffmpeg
from PIL import Image
from math import floor

w=Path(__file__).resolve().parent
roll=w.parent/'chapter-seven-dust-roll'
sys.path.insert(0,str(roll))
from encode import frame,old,overlay,newbar,smooth,dest,prev

cuts=[110695,111141,111217,111663]
names=['第七节_翻转门扫过尘埃_两例对照.mp4','第七节_尘埃倒带与滚转预位_两例对照.mp4','第七节_滚转门尘埃螺旋出射_两例对照.mp4']

def position(t):
    return 1737-(1737-1291)*smooth(t/42)

def rewind(i):
    p=position(i);j=floor(p)
    if j==1737 or i==42:return old(j).copy()
    im=Image.blend(old(j),old(j+1),p-j)
    if abs(position(i+.5)-position(i-.5))>4:
        exposure=Image.blend(old(round(position(i-.14))),old(round(position(i+.14))),.5)
        im=Image.blend(im,exposure,.34)
    return im

def video(which):
    n=cuts[which+1]-cuts[which]
    name=names[which];path=w/name
    legend=newbar() if which==2 else Image.open(prev/'strain-legend.png').convert('RGBA')
    ff=[imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080',
        '-framerate','60','-i','pipe:0','-frames:v',str(n),'-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1',
        '-an','-c:v','libx264','-threads','6','-preset','fast','-crf','15','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709',
        '-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(path)]
    with subprocess.Popen(ff,stdin=subprocess.PIPE) as enc:
        try:
            for i in range(n):
                if which==0:
                    im=old(1291+i).copy()
                    a=smooth((i-110)/16)
                elif which==1:
                    if i<43:im=rewind(i)
                    else:
                        t=(i-43)*53/32;j=floor(t)
                        im=frame(roll/'bridge-frames'/f'f{j:04d}.png')
                        if j<53 and t>j:
                            im=Image.blend(im,frame(roll/'bridge-frames'/f'f{j+1:04d}.png'),t-j)
                        if t>45:
                            im=Image.blend(im,frame(roll/'roll-frames/f0000.png'),smooth((t-45)/8))
                    a=1-smooth((i-28)/11)
                else:
                    im=frame(w/'frames'/f'f{i:04d}.png')
                    a=smooth((i-12)/20)
                enc.stdin.write(overlay(im,legend,a).tobytes())
            enc.stdin.close()
            if enc.wait():raise RuntimeError('编码失败')
        except BaseException:enc.kill();raise
    cap=cv2.VideoCapture(str(path))
    assert [cap.get(k) for k in [3,4,5,7]]==[1920,1080,60,n]
    cap.release()
    assert not (dest/name).exists()
    path.replace(dest/name)
    print(name,n)
if __name__=='__main__':video(int(sys.argv[1]))
