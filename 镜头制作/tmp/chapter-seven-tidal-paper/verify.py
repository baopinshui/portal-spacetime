from pathlib import Path
import os,json,math
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from build import w,prev,bounds,base,media,names,probe

def frame(p,k):
    c=cv2.VideoCapture(str(p));c.set(cv2.CAP_PROP_POS_FRAMES,k);ok,a=c.read();c.release()
    assert ok,(p,k)
    return a

out=w/'premiere-speed-form.mp4'
probe(out,834)
a=frame(prev/'premiere-review.mp4',1349)
b=frame(out,0)
d=cv2.absdiff(a[:900],b[:900]).mean()
assert d<9,('join',d)
# Inspect actual Premiere pictures against the rendered paper and against the
# moving outgoing pair. Exclude the separate subtitle track from the comparison.
for k in (66,185,334,445,680,833):
    raw=cv2.imread(str(w/'frames'/f'f{k:04}.jpg'))
    program=frame(out,k)
    d=cv2.absdiff(program[110:890,170:1730],raw[110:890,170:1730]).mean()
    assert d<8,(k,d)
for k in (23,40):
    raw=cv2.imread(str(w/'push'/f'f{k:04}.jpg'));program=frame(out,k)
    d=cv2.absdiff(program[700:870],raw[700:870]).mean()
    assert d<7,(k,d)
for p in (media/n for n in names):assert p.is_file()
# Inspect the line in Premiere's decoded picture, separately from the panel comparison.
section=json.loads((w/'section.json').read_text('utf8'))
def ease(k,a,b):
    t=max(0.,min(1.,(k-a)/(b-a)))
    return t**3*(10+t*(-15+6*t))
def screen(u,v,k):
    z=ease(k,222,408)
    angle=-.026;zoom=540/((10.84+(5.22-10.84)*z)*math.tan(math.pi/9))*5.76/900
    x,y=u-600,v-(400+(263-400)*z)
    return np.array([960+zoom*(math.cos(angle)*x+math.sin(angle)*y),
                     540+zoom*(-math.sin(angle)*x+math.cos(angle)*y)])
for k in (286,311,445,773):
    row=section['rows'][k];amount=ease(k,246,311)
    assert len(row)==11 and min(n['change'] for n in row)<0<max(n['change'] for n in row)
    tips=np.stack([screen(600-(366/section['width'])*n['x'],310-1070*n['change']*amount,k) for n in row])
    program=frame(out,k)
    for a,b in zip(tips,tips[1:]):
        xy=np.rint(a+np.arange(.16,.85,.07)[:,None]*(b-a)).astype(int)
        colors=program[xy[:,1],xy[:,0]].astype(int)
        if k==286:
            # While the tips are still growing, the line shares the arrows' partial opacity.
            assert np.median(colors[:,2])<146 and np.mean(colors[:,0]-colors[:,2])>9,(k,a,b)
        else:
            assert np.median(colors[:,2])<90 and np.mean(colors[:,0]-colors[:,2])>29,(k,a,b)
# Check the former leader and label area in the final timeline export.
old=frame(w/'premiere-terminal-line.mp4',773)
right=600-(366/section['width'])*row[-1]['x']
y=310-1070*row[-1]['change']-17
box=np.array([screen(u,v,773) for u in (right+5,right+130) for v in (y-15,y+20)])
left,top=box.min(0).astype(int);right,bottom=box.max(0).astype(int)
old_ink=(old[top:bottom,left:right].max(axis=2)<120).sum()
new_ink=(program[top:bottom,left:right].max(axis=2)<120).sum()
assert old_ink>100 and new_ink<old_ink*.35,(new_ink,old_ink)
prior=w/'premiere-synced-arrows.mp4'
for k,visible in [(478,(False,False,False)),(508,(True,False,False)),(550,(True,True,False)),(620,(True,True,True)),(833,(True,True,True))]:
    ref=frame(prior,k);current=frame(out,k)
    for paper_y,present in zip([398,433,473],visible):
        mid=screen(600,paper_y,k).astype(int)
        cut=np.s_[mid[1]-18:mid[1]+18,mid[0]-280:mid[0]+280]
        added=((ref[cut].min(axis=2)>170)&(current[cut].max(axis=2)<160)).sum()
        assert (added>450 if present else added<50),(k,paper_y,int(added),present)
    assert cv2.absdiff(ref[980:],current[980:]).mean()<3,(k,'subtitles')
marks=[(286,'尘埃过门'),(509,'入射速度与门心速度'),(556,'低速能量守恒'),(773,'法向速度变化与梯度')]
sheet=Image.new('RGB',(1240,754),(28,30,34))
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
for i,(k,title) in enumerate(marks):
    a=frame(out,k);im=Image.fromarray(a[:,:,::-1]);p=i%2*620,i//2*377
    sheet.paste(im.resize((620,349),Image.Resampling.LANCZOS),p)
    n=base+k
    ImageDraw.Draw(sheet).text((p[0]+10,p[1]+350),f'00:{n//3600:02}:{n//60%60:02}:{n%60:02}　{title}',font=font,fill='white')
sheet.save(w/'速度推导_实帧.jpg',quality=95)
Image.fromarray(frame(out,773)[:,:,::-1]).save(w/'门心速度代入_近景.jpg',quality=95)
publication=w.parents[1]/'视频输出/零厚翻转门_纸上尘埃出射速度.mp4'
stage=w/'verified-review.mp4'
if stage.exists():stage.unlink()
os.link(out,stage);os.replace(stage,publication)
os.link(out,stage);os.replace(stage,w/'premiere-review.mp4')
print(publication,flush=True)
