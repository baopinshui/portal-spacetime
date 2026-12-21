from pathlib import Path
import sys, json, subprocess
from PIL import Image
import numpy as np, cv2,imageio_ffmpeg
w=Path(__file__).resolve().parent
folder=w.parents[1]/'剪辑/视频';bg='第六节_自由飞入B门左侧视界并从A门出射.mp4'
N=702
def install(name,n):
    cap=cv2.VideoCapture(str(w/name))
    assert [cap.get(k) for k in [7,3,4,5]]==[n,1920,1080,60]
    cap.release()
    assert not (folder/name).exists()
    (w/name).replace(folder/name)
def background():
    assert all((w/'full'/f'f{i:04d}.jpg').exists() for i in range(N))
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-i',str(w/'full/f%04d.jpg'),'-frames:v',str(N),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-preset','fast','-threads','8','-crf','16','-g','120','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(w/bg)],check=True)
    install(bg,N)
if __name__=='__main__':
    background()
