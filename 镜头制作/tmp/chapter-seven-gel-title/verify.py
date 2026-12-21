from pathlib import Path
import json,gzip,xml.etree.ElementTree as E,sys,cv2,numpy as np
from PIL import Image,ImageFont,ImageDraw
w=Path(__file__).resolve().parent;shared=w.parent/'chapter-six-intuition';sys.path.insert(0,str(shared));from captions import captions
project=w.parents[1]/'剪辑/传送门.prproj';before=w/'before.prproj';vdir=project.parent/'视频';vname='第七节_凝胶法向切断与断面应力标题.mp4'
start,end,T=107826,108551,4233600000
src=(shared/'verify.py').read_text('utf8');ns=dict(gzip=gzip,E=E);exec(src[src.index('def track_rows'):src.index('def rgb(')],ns)
rows=ns['track_rows'](project);rows.remove(('传送门','VideoClipTrack','0','ClipItems',start*T,end*T));assert rows==ns['track_rows'](before);c=captions(before);assert c==captions(project)
assert [s for s in c if start<=s[0]<end]==[(start,108143,'现在，我们终于可以直面传送门悖论的非惯性版本了！')];assert any(s[0]==end for s in c)
def pr(k):return Image.open(w/'program'/('pr-'+str(start+k)+'.png')).convert('RGB')
def a(im):return np.asarray(im.crop((0,0,1920,936)).resize((480,234)),float)
cap=cv2.VideoCapture(str(vdir/vname));assert [cap.get(i) for i in (3,4,5,7)]==[1920,1080,60,725];errors=[]
for k in [0,60,190,270,344,420,477,518,724]:
 cap.set(1,k);ok,img=cap.read();assert ok;errors.append(abs(a(pr(k))-a(Image.fromarray(img[:,:,::-1]))).mean())
assert max(errors)<6,errors;cap.release()
seam=abs(a(pr(-1))-a(pr(0))).mean();assert seam<4.0,seam
ink=np.array(Image.open(w/'ink.png'))>220;physical=np.array(pr(724),int);red=(physical[:,:,0]>110)&(physical[:,:,0]>physical[:,:,1]*1.9)&(physical[:,:,0]>physical[:,:,2]*1.55)
lines=json.loads((w/'title-layout.json').read_text('utf8'))
support=[]
for title,x,y,sz in lines:
 k=ink[y:y+sz,x:min(1920,x+(len(title)+1)*sz)];r=red[y:y+sz,x:min(1920,x+(len(title)+1)*sz)];support.append(round((r&k).sum()/k.sum(),4))
assert min(support)>.94,support
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
sheet=Image.new('RGB',(1440,600),'#1a1f25');d=ImageDraw.Draw(sheet)
def tc(f):return f'00:{f//3600:02}:{f//60%60:02}:{f%60:02}'
for i,(k,label) in enumerate([(0,'承接上一镜'),(190,'到达 A 门'),(270,'法向入射'),(344,'断面露出'),(420,'推近断面'),(724,'第七节')]):
 x=i%3*480;y=i//3*300;sheet.paste(pr(k).resize((480,270),Image.Resampling.LANCZOS),(x,y));d.text((x+7,y+272),tc(start+k)+'   '+label,fill='#f4f5f6',font=font)
sheet.save(w/'第七节转场_PR实帧.jpg',quality=94)
pr(724).save(w/'第七节_断面标题.jpg',quality=94)
print('PR vs master',max(errors),'first-frame seam',seam,'glyph coverage',support,'times',tc(start),tc(end))
