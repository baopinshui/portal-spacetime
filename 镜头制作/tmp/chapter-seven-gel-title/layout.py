from prepare import *
import cv2
rgb=np.asarray(Image.open(w/'maskcut/f0517.png').convert('RGB'))
ok=(rgb[:,:,1]>200)&(rgb[:,:,0]<75)&(rgb[:,:,2]<100)
cost=np.maximum(0,1-distance_transform_edt(ok)/3).astype('f4')
design=[('第七节',38,0,0),('一切问题的解答',58,9,65),('动态弯曲时空背景下的',44,18,154),('相对论性有限元模拟',45,54,220)]
xs=np.arange(1100,1316,2);ys=np.arange(235,493,2)
yy,xx=np.meshgrid(ys,xs,indexing='ij')
tables=[];inds=[];tot=0
for txt,sz,ox,oy in design:
 font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',sz*2)
 b=font.getbbox(txt,anchor='lt');img=Image.new('L',(b[2]+4,b[3]+4));ImageDraw.Draw(img).text((0,0),txt,font=font,fill=255,anchor='lt')
 m=np.asarray(img.resize((img.width//2,img.height//2),Image.Resampling.LANCZOS)).astype('f4')/255
 v=cv2.matchTemplate(cost[205:860,1060:1810],m,cv2.TM_CCORR)/m.sum()
 best=np.ones(xx.shape)*10;ix=np.zeros(xx.shape,int);iy=ix.copy()
 for dx in range(-8,9,4):
  for dy in range(-15,16,3):
   X=xx+ox+dx;Y=yy+oy+dy; val=v[Y-205,X-1060]+.000008*(abs(dx)+abs(dy))
   choose=val<best;best[choose]=val[choose];ix[choose]=X[choose];iy[choose]=Y[choose]
 tot+=best;inds.append((ix,iy,best))
tot+=.0000015*(abs(xx-1220)+abs(yy-364))
j,i=np.unravel_index(np.argmin(tot),tot.shape)
img=Image.new('L',(3840,2160));d=ImageDraw.Draw(img);rows=[]
for (txt,sz,ox,oy),(ix,iy,best) in zip(design,inds):
 x,y=int(ix[j,i]),int(iy[j,i]);rows.append((txt,x,y,sz));print(txt,x,y,sz,'miss',round(float(best[j,i]),5))
 d.text((2*x,2*y),txt,font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',sz*2),fill=255,anchor='lt')
d0=distance_transform_edt(np.asarray(img)<128);v=np.clip(1-d0/5.,0,1);v=v*v*(3-2*v)
Image.fromarray(np.uint8(np.maximum(v,np.asarray(img)/255)*255)).resize((1920,1080),Image.Resampling.LANCZOS).save(w/'ink.png')
(w/'title-layout.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
