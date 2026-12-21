# coding: utf-8
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import cv2
w=Path(__file__).resolve().parent
root=w.parents[1]
names=['惯性门高速扫过','第四节_双门四钟_整点进位','第四节_双门四钟_绕钟穿门与后拉','第四节_双门运动假设与度规问号','第四节_门内外路径比较地面钟','第四节_远距双门_整点进位','第四节_双门四钟与同一时空揭晓','第三节_纸面孔口滑动','第五节_嵌入纸面与双孔同步翻转','第六节_门面三只圆盘钟翻转一周','第六节_三只指针钟的走时差','第六节_翻转后圆盘钟读数','第四节_门内外路径并排判读','第四节_门内外路径_左右竖分屏']
sheet=Image.new('RGB',(840,len(names)*112),'#171921')
d=ImageDraw.Draw(sheet)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',13)
for i,name in enumerate(names):
 c=cv2.VideoCapture(str(root/'剪辑/视频'/(name+'.mp4')));n=int(c.get(7))
 d.text((2,i*112),f'{name}  {n}',font=font,fill='white')
 for j,f in enumerate([0,.21,.47,.76,.96]):
  c.set(0+1,int(f*n));ok,m=c.read()
  if ok:sheet.paste(Image.fromarray(cv2.resize(m,(166,92))[:,:,::-1]),(j*168,i*112+19))
 c.release()
sheet.save(w/'sources.jpg',quality=90)
thumb=Image.new('RGB',(720,3*137));d=ImageDraw.Draw(thumb)
for i,k in enumerate([0,100,1000,2696,2930,3050,3180,3289]):
 im=Image.open(w/'scout'/f'f{k:04d}.jpg');thumb.paste(im.resize((240,135)),(i%3*240,i//3*137));d.text((i%3*240,i//3*137),str(k),fill='white')
thumb.save(w/'camera.jpg')

