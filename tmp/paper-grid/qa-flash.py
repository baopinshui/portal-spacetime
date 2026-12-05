from project import *
from PIL import Image,ImageDraw,ImageFont
old=cv2.VideoCapture('剪辑/视频/paper-portal.mp4');new=cv2.VideoCapture(str(d/'flash-fixed.mp4'))
def im(v,n):
 v.set(1,n);ok,x=v.read();assert ok;return x
for n in [1230,1820,1925,2015,2100]:
 a=im(old,n);b=im(new,n);m=cv2.imdecode(np.fromfile(d/f'legacy/m{n}.png','uint8'),1)[:,:,2];ga=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY);gb=cv2.cvtColor(b,cv2.COLOR_BGR2GRAY)
 if n>=1800:
  med=cv2.medianBlur(ga,5).astype(float);r=(med>165)&(m>0)&(med-ga>15)&(a[:,:,2].astype(float)-a[:,:,0]<42)
  if r.any():print(n,int(r.sum()),'crack intensity deficit:',np.median((med-ga)[r]),np.median((cv2.medianBlur(gb,5).astype(float)-gb)[r]))
 if n==1925:
  # Crop around the semicircular join on the upper-left of the opening.
  box=(135,193,740,420);o=Image.new('RGB',(620,523),(28,32,34));draw=ImageDraw.Draw(o);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
  for j,pic in enumerate([a,b]):
   y=260*j;draw.text((8,y+4),['修正前','修正后'][j],font=font,fill='white');o.paste(Image.fromarray(pic[:,:,::-1]).crop(box),(8,y+30))
  o.save(d/'孔口接边对照.png')
  assert np.median((cv2.medianBlur(gb,5).astype(float)-gb)[r])<5
