from pathlib import Path
import subprocess, sys
import cv2, numpy as np, imageio_ffmpeg
p=Path(__file__).resolve().parent
media=Path('剪辑/视频');dst=media/'第四节_双门运动假设与度规问号.mp4'
ff=imageio_ffmpeg.get_ffmpeg_exe();cv2.setNumThreads(3)
W,H=1920,1080
def ease(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)
# Carry the previous alpha layer into the focus pull with the rest of the shot.
raw=subprocess.check_output([ff,'-loglevel','error','-ss','21.5','-i',str(media/'第四节_四钟时间等式与问号.mov'),'-frames:v','1','-f','rawvideo','-pix_fmt','bgra','pipe:1'])
over=np.frombuffer(raw,np.uint8).reshape(H,W,4)
ox,oy,ow,oh=cv2.boundingRect(over[:,:,3])
sprite=over[oy:oy+oh,ox:ox+ow]
aw=sprite[:,:,3:4].astype(np.float32)/255
rgb=sprite[:,:,:3].astype(np.float32)*aw
x,y,w,h=188,144,1544,736
def read(phase,n):
    im=cv2.imdecode(np.fromfile(p/phase/f'f{n:04}.jpg',np.uint8),cv2.IMREAD_COLOR)
    if im is None:raise IOError((phase,n))
    return im
def frame(n):
    bg=read('background',n)
    part=bg[oy:oy+oh,ox:ox+ow]
    part[:]=np.rint(part*(1-aw)+rgb).astype(np.uint8)
    blur=ease(n/38)*(1-ease((n-938)/37))
    if blur:
        small=cv2.resize(bg,(480,270),interpolation=cv2.INTER_AREA)
        small=cv2.GaussianBlur(small,(0,0),5.3,borderType=cv2.BORDER_REPLICATE)
        soft=cv2.resize(small,(W,H),interpolation=cv2.INTER_LINEAR)
        bg=cv2.addWeighted(bg,1-blur,soft,.62*blur,0)
    alpha=ease((n-9)/30)*(1-ease((n-938)/32))
    if alpha:
        fg=read('front',n)
        rect=bg[y-2:y+h+2,x-2:x+w+2]
        inset=cv2.copyMakeBorder(fg,2,2,2,2,cv2.BORDER_CONSTANT,value=(148,145,137))
        cv2.addWeighted(inset,alpha,rect,1-alpha,0,dst=rect)
    return bg
if '--proof' in sys.argv:
    nums=[0,46,295,450,630,755,887,1220]
    sheet=np.vstack([np.hstack([cv2.resize(frame(k),(440,248)) for k in nums[j:j+2]]) for j in range(0,len(nums),2)])
    cv2.imencode('.jpg',sheet)[1].tofile(p/'proof.jpg');sys.exit()
args=[ff,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-video_size','1920x1080','-framerate','60','-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-preset','veryfast','-crf','15','-threads','6','-movflags','+faststart',str(dst)]
with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
    for n in range(1242):
        proc.stdin.write(memoryview(frame(n)))
    proc.stdin.close()
    if proc.wait():raise RuntimeError('encode failed')
v=cv2.VideoCapture(str(dst));spec=[int(v.get(i)) for i in [cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT,cv2.CAP_PROP_FPS,cv2.CAP_PROP_FRAME_COUNT]]
assert spec==[1920,1080,60,1242],spec
print(dst,spec)
