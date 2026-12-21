from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
import numpy as np, cv2
folder=Path('tmp/inertial-title')
w,h=1792,480
im=Image.new('L',(w,h))
d=ImageDraw.Draw(im)
for text,size,cy in [('第三节',80,78),('门的惯性运动',238,296)]:
 font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',size)
 l,t,r,b=d.textbbox((0,0),text,font=font)
 d.text((round((w-l-r)/2),round(cy-(t+b)/2)),text,font=font,fill=255)
mask=(np.asarray(im)>128).astype('uint8')
outside=cv2.distanceTransform(1-mask,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
inside=cv2.distanceTransform(mask,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
dist=np.clip(np.round(128+(outside-inside)*3),0,255).astype('uint8')
Image.fromarray(dist).save(folder/'glyph.png')
