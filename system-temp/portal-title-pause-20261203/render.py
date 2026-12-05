from pathlib import Path
import math, subprocess, tempfile, os
import cv2, imageio_ffmpeg
import numpy as np
from PIL import Image
video=Path('剪辑/视频')
work=Path(r'C:/Users/bcy00/AppData/Local/Temp/portal-title-pause-20261203')
target=video/'片名_四行硬切入场_组间一秒.mov'
# Reuse the title artwork, the background scrim and the camera used by the orbital shot.
template=Path('tmp/title-cards/cards.py').read_text('utf-8')
exec(template[:template.index('p=project(439')],globals())
original_glyphs=Image.new('L',(W,H))
for glyph_mask,x,y in main:
    original_glyphs.paste(glyph_mask,(x,y))
box=original_glyphs.getbbox()
glyphs=np.array(original_glyphs.crop(box))
height,width=glyphs.shape
centered=((W-width)/2,(H-height)/2)
# Right and top margins leave the entire block inside the title-safe region.
upper_right=(W-155-width,108)
def stamp(image,point,opacity=1,ink=glyphs):
    x,y=point
    bx,by=math.floor(x),math.floor(y)
    matrix=np.float32([[1,0,x-bx],[0,1,y-by]])
    mask=cv2.warpAffine(ink,matrix,(width+1,height+1),flags=cv2.INTER_LINEAR)
    if opacity<1: mask=np.rint(mask*opacity).astype(np.uint8)
    image.paste((251,250,246,255),(bx,by,bx+width+1,by+height+1),Image.fromarray(mask))
    return image
def text_position(i):
    t=ease((i-69)/30)
    return ((1-t)*centered[0]+t*upper_right[0],(1-t)*centered[1]+t*upper_right[1])
ff=imageio_ffmpeg.get_ffmpeg_exe()
raw=subprocess.check_output([ff,'-v','error','-ss',str(237/60),'-i',str(video/'静态相机跟拍_B门吞入_A门出射与碰撞_v3.3无雾.mp4'),'-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','pipe:1'])
blue=Image.frombytes('RGB',(W,H),raw).convert('RGBA')
assert np.asarray(blue)[:,:,1].max()<30
scrim=Image.new('RGBA',(W,H))
scrim.putalpha(shade)
# Keep every line anchored to the complete title throughout its stepped reveal.
opening=[]
partial=Image.new('L',(width,height))
for mask,x,y in main[:3]:
    partial.paste(mask,(x-box[0],y-box[1]))
    opening.append(stamp(blue.copy(),centered,ink=np.array(partial)).tobytes())
hold=stamp(blue.copy(),centered).tobytes()
settled=stamp(scrim.copy(),upper_right).tobytes()
def frame(i):
    if i<2: return opening[0]
    if i<62: return opening[1]
    i-=44
    if i<20: return opening[2]
    if i<70: return hold
    k=i-60
    if i>=100:
        if k<=181: return settled
        return stamp(scrim.copy(),upper_right,1-ease((k-181)/18)).tobytes()
    pos=text_position(i)
    foreground=np.asarray(stamp(blue.copy(),pos))[:,:,:3]
    background=np.asarray(stamp(scrim.copy(),pos))
    pts=project(239+k)
    pivot=(pts.min(axis=0)+pts.max(axis=0))/2
    scale=math.exp(math.log(14)*(1-ease((k-9)/24)))*.985
    pts=pivot+(pts-pivot)*scale
    mask=np.zeros((H,W),np.uint8)
    cv2.fillConvexPoly(mask,np.rint(pts*16).astype(np.int32),255,cv2.LINE_AA,shift=4)
    m=mask[:,:,None].astype(np.float32)/255*(1-ease((k-33)/7))
    opacity=(1-m)*(background[:,:,3:4].astype(np.float32)/255)
    a=m+opacity
    rgb=(m*foreground+opacity*background[:,:,:3])/a
    return np.concatenate((np.clip(rgb+.5,0,255).astype(np.uint8),np.clip(a*255+.5,0,255).astype(np.uint8)),axis=2).tobytes()
assert not target.exists()
with tempfile.NamedTemporaryFile(dir=video,suffix='.staged.mov',delete=False) as tmp:
    staged=Path(tmp.name)
try:
    enc=subprocess.Popen([ff,'-y','-v','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{W}x{H}','-framerate','60','-i','pipe:0','-an','-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le','-threads','6',str(staged)],stdin=subprocess.PIPE)
    for i in range(304):
        enc.stdin.write(frame(i))
    enc.stdin.close()
    assert enc.wait()==0
    cap=cv2.VideoCapture(str(staged));assert cap.get(cv2.CAP_PROP_FPS)==60 and int(cap.get(cv2.CAP_PROP_FRAME_COUNT))==304;cap.release()
    os.replace(staged,target)
finally:
    if staged.exists(): staged.unlink()
print('title ink size',width,height,'from',centered,'to',upper_right,'target',target)

