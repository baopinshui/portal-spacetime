from prepare import *
import cv2,sys
from scipy.ndimage import distance_transform_edt
size=2
full=(w/'maskfull/f0517.png').exists()
p=w/('maskfull' if full else 'mask')/'f0517.png'
rgb=np.asarray(Image.open(p).convert('RGB').resize((1920,1080),Image.Resampling.NEAREST))
green=(rgb[:,:,1]>200)&(rgb[:,:,0]<75)&(rgb[:,:,2]<100)
# A few pixels' clearance also protects antialiased stroke edges.
distance=distance_transform_edt(green)
penalty=np.maximum(0,1-distance/5).astype(np.float32)
lines=[('第七节',37,1215,342),('一切问题的解答',58,1215,420),('动态弯曲时空背景下的',44,1242,524),('相对论性有限元模拟',45,1275,605)]
positions=[]
for text,sz,idealx,idealy in lines:
 f=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',sz*size);box=f.getbbox(text,anchor='lt')
 m=Image.new('L',(box[2]+2,box[3]+2));ImageDraw.Draw(m).text((0,0),text,fill=255,font=f,anchor='lt')
 m=np.asarray(m.resize((m.width//size,m.height//size),Image.Resampling.LANCZOS))/255.
 maxx=min(1765-m.shape[1],idealx+185)
 minx=max(1110,idealx-60,positions[-1][0]+(5 if len(positions)>1 else -20) if positions else 1100)
 lowy=max(idealy-49,positions[-1][1]+positions[-1][2]+22 if positions else 220);highy=idealy+72
 box=penalty[lowy:highy+m.shape[0],minx:maxx+m.shape[1]]
 val=cv2.matchTemplate(box,m.astype('f4'),cv2.TM_CCORR)/m.sum()
 yy,xx=np.indices(val.shape);xx+=minx;yy+=lowy
 score=val+.0000010*abs(xx-idealx)+.0000012*abs(yy-idealy)
 iy,ix=np.unravel_index(np.argmin(score),score.shape)
 x,y=xx[iy,ix],yy[iy,ix];positions.append((x,y,sz));print(text,x,y,sz,'penalty',float(val[iy,ix]),flush=True)
img=Image.new('L',(1920*size,1080*size));d=ImageDraw.Draw(img)
for (txt,sz,_,__),(x,y,sz) in zip(lines,positions):
 f=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',sz*size)
 d.text((int(x)*size,int(y)*size),txt,font=f,fill=255,anchor='lt')
d0=distance_transform_edt(np.asarray(img)<128);v=np.clip(1-d0/(2.5*size),0,1);v=v*v*(3-2*v)
Image.fromarray(np.uint8(np.maximum(v,np.asarray(img)/255)*255)).resize((1920,1080),Image.Resampling.LANCZOS).save(w/'ink.png')
