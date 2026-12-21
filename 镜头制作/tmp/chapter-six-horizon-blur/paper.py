from pathlib import Path
from PIL import Image,ImageDraw
import cv2,numpy as np,subprocess,imageio_ffmpeg,sys
w=Path(__file__).resolve().parent
folder=w.parents[1]/'剪辑/视频'
name='第六节_Bi与Cao原文_翻阅至视界阴影图14.mp4'
W,H=1298,866
dpi_width=595.276
N=369
def smooth(x):
    u=np.clip(x,0,1)
    return u*u*u*(10-15*u+6*u*u)
def crop(page,box):
    x,y,width=box;s=page.width/dpi_width
    return np.asarray(page.resize((W,H),Image.Resampling.LANCZOS,
        box=(x*s,y*s,(x+width)*s,(y+width*H/W)*s))).copy()
boxes=[(18,3,559)]+[(27,16,542)]*8
pages=[Image.open(w/f'bi-{n:02d}.jpg').convert('RGB') for n in range(1,10)]
book=[crop(p,b) for p,b in zip(pages,boxes)]
detail=Image.open(w/'pdf/detail9.png').convert('RGB')
# Figure 14 occupies the upper right column. Preserve its two panels, axes, and complete caption.
close=(292,19,273)
endview=crop(detail,close)
X=np.arange(W,dtype=np.float32)[None,:]
Y=np.linspace(-1,1,H,dtype=np.float32)[:,None]
def turn(front,under,amount):
    f=smooth(amount)
    if f<=0:return front
    if f>=1:return under
    wave=np.sin(np.pi*f)
    spine=(W-1)*(1-f)+wave*(.037*W*Y+.015*W*(1-Y*Y))
    radius=wave*W*.052
    d=(X-spine)/radius
    # Project the curved edge as a cylinder. Its reverse carries a faint show-through of the print.
    result=under.copy()
    shadow=np.exp(-np.maximum(d-1,0)*1.7)*.22*wave
    old=(d<-.68)
    result[old]=front[old]
    behind=(d>1)&(d<6)
    result[behind]=np.uint8(np.rint(under[behind]*(1-shadow[behind,None])))
    curl=(d>=-.68)&(d<=1)
    yy,xx=np.nonzero(curl)
    if len(xx):
        v=(d[yy,xx]+.68)/1.68
        theta=np.arcsin(np.clip(v,0,1))
        source_x=np.rint(spine[yy,0]+radius*(np.pi-theta)).astype(int).clip(0,W-1)
        ink=front[yy,source_x].astype(np.float32)
        whiten=(.82+.12*v)[:,None]
        tint=(1-.20*np.exp(-v*7)-.25*v**3)[:,None]
        result[yy,xx]=np.rint(((1-whiten)*ink+255*whiten)*tint).clip(0,255).astype('uint8')
    return result
def frame(k):
    if k<54:return book[0]
    if k<138:
        phase=(k-54)/14;i=int(phase);return turn(book[i],book[i+1],phase-i)
    if k<220:return book[6]
    if k<246:
        phase=(k-220)/13;i=int(phase)+6;return turn(book[i],book[i+1],phase-int(phase))
    if k>=268:return endview
    u=smooth((k-246)/22);start=np.array(boxes[-1]);goal=np.array(close)
    # Exponential change in field of view makes the zoom visually uniform.
    width=start[2]*(goal[2]/start[2])**u
    f=(start[2]-width)/(start[2]-goal[2]);b=start+(goal-start)*f
    return crop(detail,b)
def sample():
    out=Image.new('RGB',(3*382,2*270),'#303237')
    for i,k in enumerate([25,64,170,239,282,330]):
        out.paste(Image.fromarray(frame(k)).resize((382,255)),(i%3*382,i//3*270))
    out.save(w/'pdf/crops.jpg',quality=95)
def render():
    target=folder/name
    assert not target.exists()
    with subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-s',f'{W}x{H}','-pix_fmt','rgb24','-r','60','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p','-c:v','libx264','-preset','fast','-crf','13','-threads','8','-g','90','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(w/name)],stdin=subprocess.PIPE) as proc:
        for k in range(N):proc.stdin.write(frame(k).tobytes())
        proc.stdin.close();assert proc.wait()==0
    cap=cv2.VideoCapture(str(w/name));assert [cap.get(i) for i in (7,3,4,5)]==[N,W,H,60];cap.release()
    (w/name).replace(target)
if __name__=='__main__':
    {'sample':sample,'render':render}[sys.argv[1]]()
