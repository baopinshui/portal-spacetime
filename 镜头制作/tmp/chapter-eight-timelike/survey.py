from check import *
from PIL import ImageDraw
import re
out=here/'survey'
out.mkdir(exist_ok=True)
lines=Path('scan-result.txt').read_text('utf-8-sig').splitlines()
allclips=[s.split(',') for s in lines if s.startswith(('V1,','V2,','V3,'))]
med=[]
for tr,name,a,b,ip,op,disabled,path,_ in allclips:
 a,b,ip=map(int,(a,b,ip))
 if a<122743:continue
 if tr!='V1' and not (147657<=a<152098):continue
 cap=cv.VideoCapture(path)
 if not cap.isOpened():print('failed',name); continue
 for t in ([.18,.55,.86] if 129515<=a<132494 or '参数' in name or '虚焦' in name else [.5]):
  k=int(t*(b-a))
  cap.set(cv.CAP_PROP_POS_FRAMES,ip+k)
  ok,img=cap.read()
  if not ok: print('failed frame',a+k); continue
  file=out/f'{a+k}-{tr}.jpg'
  cv.imwrite(str(file),cv.resize(img,(384,216),interpolation=cv.INTER_AREA),[cv.IMWRITE_JPEG_QUALITY,92])
  med.append(file)
 cap.release()
montage(sorted(med),'survey.jpg',216,7)
print(len(med))
