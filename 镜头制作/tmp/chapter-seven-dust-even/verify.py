from pathlib import Path
import gzip,json,sys,subprocess,xml.etree.ElementTree as E
import numpy as np,imageio_ffmpeg
from PIL import Image,ImageDraw,ImageFont
from encode_even import w,prev,roll,dest,cuts,names

root=w.parents[1]
sys.path.insert(0,str(root/'tmp/chapter-six-intuition'))
from captions import captions
project=root/'剪辑/传送门.prproj'
src=(root/'tmp/chapter-six-intuition/verify.py').read_text('utf8')
context=dict(gzip=gzip,E=E)
exec(src[src.index('def track_rows'):src.index('def rgb(')],context)
assert captions(w/'before.prproj')==captions(project)
def rest(project,bounds):
    rows=context['track_rows'](project)
    for a,b in zip(bounds,bounds[1:]):
        rows.remove(('传送门','VideoClipTrack','0','ClipItems',a*4233600000,b*4233600000))
    return rows
assert rest(project,cuts)==rest(w/'before.prproj',[110695,111371,111500,111663])
assert np.diff(cuts).tolist()==[446,76,446]
def crop(im):
    return np.asarray(im.convert('RGB').crop((0,0,1920,947)).resize((480,237),Image.Resampling.BOX),float)
def pr(n):return Image.open(w/f'PR-{n}.png').convert('RGB')
errors=[]
for f in sorted(w.glob('PR-*.png')):
    n=int(f.stem[3:])
    if n<cuts[0]:continue
    j=next(i for i in range(3) if cuts[i]<=n<cuts[i+1])
    raw=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-ss',f'{(n-cuts[j])/60:.9f}','-i',str(dest/names[j]),
        '-frames:v','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    mae=np.abs(crop(pr(n))-crop(Image.frombytes('RGB',(1920,1080),raw))).mean()
    assert mae<4,(n,mae)
    errors.append(mae)
assert len(errors)==13
for n in cuts[:3]:
    assert np.abs(crop(pr(n-1))-crop(pr(n))).mean()<3,n
audit=json.loads((w/'frames/scene.json').read_text())
before=json.loads((roll/'roll-frames/scene.json').read_text())
assert audit['track'][0]==before['track'][0]
for k in ['t','U']:
    assert np.allclose(audit['track'][-1][k],before['track'][-1][k],atol=2e-5),k
assert np.allclose(audit['track'][-1]['state']['q'],before['track'][-1]['state']['q'],atol=2e-5)
sheet=Image.new('RGB',(1080,462),'#181b1e')
d=ImageDraw.Draw(sheet);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
for i,(n,text) in enumerate([(110844,'翻转门扫入'),(111140,'第一次出射'),(111185,'倒带回位'),
                             (111217,'滚转入射初态'),(111414,'穿过滚转门'),(111662,'螺旋状出射')]):
    x=i%3*360;y=i//3*231
    sheet.paste(pr(n).resize((360,202),Image.Resampling.LANCZOS),(x,y))
    d.text((x+7,y+205),f'{n//3600:02d}:{(n//60)%60:02d}:{n%60:02d}   {text}',font=font,fill='white')
sheet.save(w/'两次过门等时_PR实帧.jpg',quality=94)
print('Verified V1 durations',np.diff(cuts).tolist(),'all other track timings, captions, three joins and 14 Premiere frames. Max MAE',round(max(errors),3))
