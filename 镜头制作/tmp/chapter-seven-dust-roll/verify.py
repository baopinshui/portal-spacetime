from pathlib import Path
import json,gzip,sys,subprocess,xml.etree.ElementTree as E
import numpy as np,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
from encode import w,prev,dest,begin,cut,end,names

root=w.parents[1]
sys.path.insert(0,str(root/'tmp/chapter-six-intuition'))
from captions import captions
pr=root/'剪辑/传送门.prproj'
source=(root/'tmp/chapter-six-intuition/verify.py').read_text('utf8')
ns=dict(gzip=gzip,E=E)
exec(source[source.index('def track_rows'):source.index('def rgb(')],ns)
before=ns['track_rows'](w/'before.prproj');after=ns['track_rows'](pr)
def row(a,b):return ('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000)
before.remove(row(110695,111438))
for a,b in [(110695,begin),(begin,cut),(cut,end)]:after.remove(row(a,b))
assert before==after
assert captions(w/'before.prproj')==captions(pr)
refs=[(110695,'第七节_A门从右上扫过尘埃共速出射.mp4'),(begin,names[0]),(cut,names[1])]
err=[]
def area(im):return np.asarray(im.crop((0,0,1920,947)).resize((480,237),Image.Resampling.BOX),float)
for file in sorted(w.glob('PR-*.png')):
    k=int(file.stem[3:])
    a,n=next((a,n) for a,n in reversed(refs) if k>=a)
    raw=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-ss',f'{(k-a)/60:.9f}','-i',str(dest/n),
        '-frames:v','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    mae=np.abs(area(Image.open(file).convert('RGB'))-area(Image.frombytes('RGB',(1920,1080),raw))).mean()
    assert mae<4.5,(k,mae)
    err.append(mae)
assert len(err)==13
at=lambda n:area(Image.open(w/f'PR-{n}.png').convert('RGB'))
assert abs(at(cut-1)-at(cut)).mean()<2.5
track=json.loads((w/'roll-frames/scene.json').read_text('utf8'))
assert abs(track['range']-.14375612)<1e-6
first,last=track['track'][0],track['track'][-1]
assert first['state']['q'][0]>0 and last['state']['q'][0]<0 and first['U'][3]<0<last['U'][3]

sheet=Image.new('RGB',(1080,462),'#151617')
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
d=ImageDraw.Draw(sheet)
for i,(k,l) in enumerate([(begin,'开始倒带'),(111430,'尘埃退回 A 门'),(cut,'滚转入射初态'),(111563,'开始穿过门面'),(111601,'从 B 门出射'),(111662,'出射后的扭转形状')]):
    x=i%3*360;y=i//3*231
    sheet.paste(Image.open(w/f'PR-{k}.png').convert('RGB').resize((360,202),Image.Resampling.LANCZOS),(x,y))
    d.text((x+7,y+205),f'{k//3600:02d}:{(k//60)%60:02d}:{k%60:02d}   {l}',font=font,fill='#f4f4f4')
sheet.save(w/'滚转尘埃_PR实帧.jpg',quality=93)
print('Verified complete timeline, captions, physical entry/exit and 13 Premiere frames. Max mean code difference',round(max(err),3))
