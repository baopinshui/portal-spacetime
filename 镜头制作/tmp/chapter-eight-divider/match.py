from rebuild import *
from 分割线 import divider
import compose_shot as shot
from PIL import ImageChops

# Compare the 5 columns with the earlier HUD, including the normally offscreen first pixels.
def prior_strip(k,edge=960):
    fn=prior.seam
    try:
        prior.seam=lambda _:edge
        return prior.hud(k).crop((edge-2,0,edge+3,1080))
    finally:
        prior.seam=fn
for i in [*range(0,18),18,23,24,25,48, *range(423,442)]:
    ref=prior_strip(114+i)
    strip,pos=divider(960,1080,i,exit_frame=441)
    assert pos==(958,0) and ref.tobytes()==strip.tobytes(),i
    hs,hp=divider(540,1080,i,exit_frame=441,horizontal=True)
    assert hp==(0,538) and hs.tobytes()==ref.transpose(Image.Transpose.TRANSPOSE).tobytes()
print('Prior HUD RGBA all 5 x 1080 pixels exact, in/out and across edit. Alpha (base,core):')
print([(i,)+tuple(divider(960,1080,i)[0].getpixel((x,700))[3] for x in (0,2)) for i in (0,4,8,9,13,17,23,24,25)])
# Decode the exported edit. Check the actual composited edge and several full frames.
pics=[];err=[];wide=[];lum=[]
cap=sp.Popen([ff,'-v','error','-xerror','-i',preview,'-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
for i in range(end-start):
    actual=np.frombuffer(cap.stdout.read(1080*1920*3),np.uint8).reshape(1080,1920,3)
    k=i-slide
    if i>50 and k not in [58,132,148,217,264]:continue
    edge=round(960*arrival(k))
    if not edge:continue
    fn=shot.draw_divider
    try:
        shot.draw_divider=lambda *args:None
        expected=shot.frame(k)
    finally:
        shot.draw_divider=fn
    ref=prior_strip(114+min(17,i))
    expected.paste(ref,(edge-2,0),ref)
    assert expected.tobytes()==frame(k).tobytes(),i
    if i in [4,8,12,17,23,24,25,48,172,288]:
        pics.append(Image.fromarray(actual).resize((480,270),Image.Resampling.LANCZOS))
    delta=cv2.absdiff(actual,np.array(expected))
    err.append(delta[:,max(0,edge-2):edge+3].mean())
    a=actual[:,max(0,edge-2):edge+3]
    b=np.array(expected)[:,max(0,edge-2):edge+3]
    lum.append(abs((a.astype(float)-b)@[.2126,.7152,.0722]).mean())
    if err[-1]>12:print(i,edge,round(err[-1],2),round(lum[-1],2),a[712].tolist(),b[712].tolist())
    wide.append(delta.mean())
assert not cap.stdout.read(1) and cap.wait()==0
print('Encoded divider max mean RGB error',max(err),'whole frame',max(wide))
print('Encoded divider max mean brightness error',max(lum))
sheet=Image.new('RGB',(960,270*5))
for j,img in enumerate(pics):sheet.paste(img,((j%2)*480,(j//2)*270))
sheet.save(work/'check.jpg',quality=95,subsampling=0)
assert max(lum)<5 and max(wide)<4
