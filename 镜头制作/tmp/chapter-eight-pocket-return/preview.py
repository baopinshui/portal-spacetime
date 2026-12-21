from prep import *
from PIL import Image
import numpy as np
def get(file,k):
 u=sp.check_output([ff,'-v','error','-ss',str(k/60),'-i',media/file,'-frames:v','1','-pix_fmt','rgba','-f','rawvideo','pipe:1'])
 return Image.frombytes('RGBA',(1920,1080),u)
def small(im):return im.convert('RGB').resize((432,243),Image.Resampling.LANCZOS)
def frame(k):
 l=sorted([r for r in rows if r[1]<=k<r[2]])
 if k<x:l=[[0,x-291,x,v1,0],[1,x-291,x,v2,0],[2,x-218,x,v3,0]]
 bg=Image.new('RGBA',(1920,1080),'black')
 for r in l:bg.alpha_composite(get(r[3],k-r[1]+r[4]))
 return bg
if __name__=='__main__':
 ks=[x-1,x,y-22,y,y+25,y+50,z-1,a,cross-1,cross+15,b-22,b-1]
 board=Image.new('RGB',(1296,972))
 for j,k in enumerate(ks):
  im=frame(k);board.paste(small(im),(432*(j%3),243*(j//3)))
  if j==0:ref=np.array(im,dtype=float)
  if j==1:print('continuity',abs(ref-np.array(im)).mean())
 board.save(w/'preview.jpg',quality=94)
