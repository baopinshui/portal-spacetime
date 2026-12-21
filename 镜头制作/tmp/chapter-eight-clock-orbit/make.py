from pathlib import Path
import sys,json,subprocess as sp
w=Path(__file__).resolve().parent
last=w.parent/'chapter-eight-transfer'
sys.path.insert(0,str(last))
from replay import start,end,n,fg,bg,ff,media,root,encoder,proof,here,stream,fade
from PIL import Image
import numpy as np,cv2
total=end-start
name='第八节_双钟叠至低光速双门与待释放方块_逆时针环绕.mp4'
video=w/name
preview=w/'第八节_低光速双门与待释放时钟_环绕预览.mp4'
def render():
    from orbit import Camera,az,pose,Z,HALF,center,C,G,H
    import time
    tick=time.monotonic()
    out=sys.stdout.buffer
    records=[]
    for width,frames in [(960,range(562)),(3840,range(562,total))]:
        camera=Camera(width)
        for k in frames:
            pic,err=camera.draw(k)
            if width>1920:pic=cv2.resize(pic,(1920,1080),interpolation=cv2.INTER_AREA)
            out.write(np.ascontiguousarray(pic))
            records.append([k,az(k),pose(k),err])
            if k%100==0 or k==total-1:print(k,round(time.monotonic()-tick,2),file=sys.stderr,flush=True)
    (w/'orbit.json').write_text(json.dumps(dict(start=start,end=end,c=C,g_after=G,separation=H,clock_center=center,height=Z,clock_size=2*HALF,omega_deg_sec=5.5,zero_frame=end,next_camera=pose(total),next_azimuth=az(total),frames=records)),encoding='utf8')
def compose():
    import background
    with sp.Popen([sys.executable,'-X','utf8',__file__,'--render'],stdout=sp.PIPE) as proc,encoder(video,total,crf=12) as writer:
        for k in range(total):
            size=(960,540) if k<562 else (1920,1080)
            im=Image.frombytes('RGB',size,proc.stdout.read(size[0]*size[1]*3))
            if k<562:im=im.resize((1920,1080),Image.Resampling.BILINEAR)
            background.plate=im
            pic=background.frame(k)
            writer.write(pic.tobytes())
        assert not proc.stdout.read(1) and proc.wait()==0
if __name__=='__main__':
    if '--render' in sys.argv:render()
    else:compose()
