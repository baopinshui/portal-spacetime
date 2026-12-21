from pathlib import Path
import sys, json, subprocess
from PIL import Image
import numpy as np, cv2,imageio_ffmpeg
w=Path(__file__).resolve().parent
old=w.parent/'chapter-six-rim-speed'
sys.path.insert(0,str(old))
import overlay
folder=w.parents[1]/'剪辑/视频';bg='第六节_超光速翻转门与静止B门分屏.mp4';alpha='第六节_门速标注淡出.mov'
N=104443-103786
def install(name,n):
    cap=cv2.VideoCapture(str(w/name))
    assert [cap.get(k) for k in [7,3,4,5]]==[n,1920,1080,60]
    cap.release()
    assert not (folder/name).exists()
    (w/name).replace(folder/name)
def fade():
    geom=json.loads((w/'scout/scene.json').read_text('utf8'))['overlay']
    assert max(abs(z['error']) for z in geom)<1e-7
    overlay.layout=([None]*51)+geom
    with subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-s','1920x1080','-pix_fmt','rgba','-r','60','-i','pipe:0','-an','-c:v','qtrle','-pix_fmt','argb',str(w/alpha)],stdin=subprocess.PIPE) as p:
        for k in range(24):
            im=overlay.paint(50+k)
            strength=1-overlay.ease(k/23)
            im.putalpha(im.getchannel('A').point(lambda x:round(x*strength)))
            p.stdin.write(im.tobytes())
        p.stdin.close();assert p.wait()==0
    install(alpha,24)
def background():
    assert all((w/'full'/f'f{i:04d}.jpg').exists() for i in range(N))
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-i',str(w/'full/f%04d.jpg'),'-frames:v',str(N),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-preset','fast','-threads','8','-crf','16','-g','120','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(w/bg)],check=True)
    install(bg,N)
if __name__=='__main__':
    {'fade':fade,'background':background}[sys.argv[1]]()
