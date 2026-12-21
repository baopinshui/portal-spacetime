import os,subprocess
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
from build import w,root,start,end,probe,previous,name,ff

src=w/'premiere-14deg-review.mp4'
def frame(file,k):
    c=cv2.VideoCapture(str(file));c.set(cv2.CAP_PROP_POS_FRAMES,k);ok,im=c.read();c.release();assert ok
    return im
def white_cube(file,k):
    im=frame(file,k)[50:1020,400:1400].astype(float);b,g,r=im.transpose(2,0,1)
    mask=((r>164)&(b>155)&(g>161)&(abs(g-r)<24)&(abs(b-r)<40)).astype('uint8')
    _,_,stats,_=cv2.connectedComponentsWithStats(mask,8)
    return stats[1+np.argmax(stats[1:,4])]
probe(src)
approved=np.asarray(Image.open(root/'视频输出/白方块_低机位14度_00时33分42秒55帧.png').convert('RGB'))
sample_index=86
raw=subprocess.check_output([ff,'-v','error','-ss',f'{sample_index/60:.9f}','-i',src,'-frames:v','1',
                             '-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24',
                             '-f','rawvideo','-threads','1','-'])
sample=np.frombuffer(raw,np.uint8).reshape(1080,1920,3)
assert cv2.absdiff(sample,approved).mean()<3,'approved camera frame'
assert cv2.absdiff(sample[975:1045,280:1640],approved[975:1045,280:1640]).mean()<4,'approved subtitle'
old=frame(previous/'premiere-review.mp4',833)
first=frame(src,0)
assert cv2.absdiff(old[:920],first[:920]).mean()<4,'join'
for k in (18,57,89,105,130,175,240,392):
    expected=frame(w/name,k)
    actual=frame(src,k)
    assert cv2.absdiff(expected[95:948],actual[95:948]).mean()<4,k
initial,compressed,rebounded=[white_cube(src,k)[1] for k in (90,107,126)]
assert compressed>initial+25 and rebounded<compressed-5,(initial,compressed,rebounded)
width=white_cube(src,90)[2]
assert width>1.2*white_cube(w/'第七节_白方块软化与气凝胶.mp4',90)[2]
for k in range(232,392,40):
    rear=lambda n:frame(src,n)[255:645,1400:1910]
    assert cv2.absdiff(rear(k),rear(k+40)).mean()>5,'desk orbit'
opaque=frame(src,90);aerogel=frame(src,392)
assert cv2.absdiff(opaque[500:760,690:1040],aerogel[500:760,690:1040]).mean()>18
sheet=Image.new('RGB',(1240,754),(27,30,32));draw=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
for i,(k,title) in enumerate([(0,'接纸面末帧'),(90,'拉远至桌面侧视'),(107,'模量降低，方块下塌'),(392,'环绕收镜，气凝胶透出桌垫纹理')]):
    p=(i%2*620,i//2*377);pic=Image.fromarray(frame(src,k)[:,:,::-1])
    sheet.paste(pic.resize((620,349),Image.Resampling.LANCZOS),p)
    n=start+k
    draw.text((p[0]+9,p[1]+351),f'00:{n//3600:02}:{n//60%60:02}:{n%60:02}　{title}',font=font,fill='white')
sheet.save(w/'方块软化与气凝胶_实帧.jpg',quality=95)
dest=root/'视频输出/白方块软化与气凝胶.mp4'
for target in (dest,w/'premiere-review.mp4'):
    if target.exists() and os.path.samefile(target,src):continue
    stage=w/'publish.mp4'
    if stage.exists():stage.unlink()
    os.link(src,stage);os.replace(stage,target)
print(f'{end-start} frames; cube width {width}; upper silhouette {initial}, {compressed}, {rebounded}; {dest}')
