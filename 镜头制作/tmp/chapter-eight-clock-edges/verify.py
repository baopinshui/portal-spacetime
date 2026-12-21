from check import *
from PIL import ImageDraw,ImageFont
before=json.loads(Path('../chapter-eight-clock-normal/plan.json').read_text('utf8'))
old=Path(before[2][2])
def compare():
 atlas=Image.new('RGB',(1224,668),(22,22,22))
 pen=ImageDraw.Draw(atlas)
 f=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',22)
 for j,p in enumerate((old,staged(2))):
  diff=[]
  for col,k in enumerate((598,599,600)):
   rgb=still(p,k-556)
   x,y=8+406*col,6+330*j
   contrast=float(rgb[400:410,529:538,1].mean()-rgb[400:410,570:580,1].mean())
   diff.append(round(contrast,1))
   im=Image.fromarray(rgb)
   atlas.paste(im.crop((380,320,780,606)),(x,y+33))
   pen.text((x+4,y+1),('原版' if not j else '修正后')+'   00:37:44:%02d'%(k-572),fill=(249,249,249),font=f)
  print(p.name, 'A face tile contrast:',diff)
  if j:assert min(diff)>45
  else:assert min(diff)<-45 and max(diff)>45
 atlas.save('门内方块_逐帧对照.png')
def joins():
 for i in [0,1,2]:
  first=staged(i)
  second=staged(i+1) if i<2 else target(3)
  k=cuts[i+1]
  a=still(first,k-cuts[i]-1)
  b=still(second,0)
  print('cut',k,'change',round(cv.absdiff(a,b).mean(),3))
if __name__=='__main__':
 compare()
 joins()
 verifyFrames()
