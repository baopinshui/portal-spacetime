from pathlib import Path
import subprocess,sys
import cv2
import imageio_ffmpeg

w=Path(__file__).resolve().parent
root=w.parents[1]
sys.path.insert(0,str(w.parent/'chapter-seven-dust-roll'))
from encode import frame,newbar,overlay,smooth
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
base=[ffmpeg,'-loglevel','error','-y']
codec=['-an','-c:v','libx264','-preset','fast','-crf','15','-threads','6','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart']
bg=sys.argv[1]=='bg'
name='第七节_滚转尘埃出射延续背景.mp4' if bg else '第七节_翻转尘埃双门全景回放_无雾.mp4'
out=w/name
if bg:
    args=base+['-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','60','-i','pipe:0','-frames:v','503','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1']+codec+[str(out)]
    bar=newbar()
    with subprocess.Popen(args,stdin=subprocess.PIPE) as enc:
        try:
            for i in range(503):
                im=frame(w/'frames'/f'f{i+446:04d}.png')
                overlay(im,bar,1-smooth(i/28))
                enc.stdin.write(im.tobytes())
            enc.stdin.close()
            if enc.wait():raise RuntimeError('背景编码失败')
        except BaseException:enc.kill();raise
else:
    subprocess.run(base+['-i',str(w/'foreground-clean.mp4'),'-vf','crop=1540:866:190:84,scale=iw:ih:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv444p,pad=1546:872:3:3:white,format=yuv420p,setsar=1']+codec+[str(out)],check=True)
cap=cv2.VideoCapture(str(out))
assert [round(cap.get(k)) for k in (3,4,5,7)]==(([1920,1080] if bg else [1546,872])+[60,503])
cap.release()
dest=root/'剪辑/视频'/name
if bg:
    assert not dest.exists()
    out.rename(dest)
else:
    out.replace(dest)
print(dest)
