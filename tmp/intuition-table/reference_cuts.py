from pathlib import Path
import gzip,xml.etree.ElementTree as E
p=Path('D:/类空观者/视频，音频，剪辑');r=E.fromstring(gzip.decompress((p/'类空观者.prproj').read_bytes()));ids={e.get('ObjectID'):e for e in r if e.get('ObjectID')}
def xml(e):return E.tostring(e,encoding='unicode')
def ref(e):return ids[e.get('ObjectRef')]
for i in ['1412','1451','1468','1469','1471']:
 e=ids[i];print('\n\n',i,xml(e)[:2400]);chain=ref(e.find('.//Components'))
 for c in chain.iter('Component'):
  if c.get('ObjectRef') is None:continue
  component=ref(c);print(component.tag,component.findtext('.//MatchName'),component.findtext('.//DisplayName'),component.findtext('.//InstanceName'))
  for par in component.iter('Param'):
   if par.get('ObjectRef'):
    prm=ref(par); print(prm.findtext('.//Name'),prm.findtext('.//StartKeyframeValue'),prm.findtext('.//Keyframes'),prm.findtext('.//StartKeyframe'))
from PIL import Image,ImageDraw
import cv2
im=Image.open(p/'meme.jpg');print('still',im.size)
v=cv2.VideoCapture(str(p/'meme.mp4'));print('movie',*[v.get(j) for j in [3,4,5,7]])
s=Image.new('RGB',(960,420));im.thumbnail((320,195));s.paste(im,(0,0))
for i,t in enumerate([0,.6,1.5,2,2.5]):
 v.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,img=v.read()
 if ok:
  im=Image.fromarray(img[:,:,::-1]);im.thumbnail((320,195));x=(i+1)%3*320;y=(i+1)//3*210;s.paste(im,(x,y));ImageDraw.Draw(s).text((x,y+187),str(t))
s.save('tmp/intuition-table/ref.jpg')
