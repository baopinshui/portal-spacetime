from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from matplotlib.mathtext import math_to_image
from matplotlib.font_manager import FontProperties
from matplotlib import rc_context
from io import BytesIO
import numpy as np
d=Path('tmp/portal-3d-metric')
out=Path('剪辑/视频')
S=2
size=(1920*S,1080*S)
def text(s,pts,bold=False):
 f=ImageFont.truetype('C:/Windows/Fonts/'+('msyhbd.ttc' if bold else 'msyh.ttc'),pts*S)
 a=Image.new('L',(2200*S,pts*S*3));ImageDraw.Draw(a).text((5,5),s,fill=255,font=f,stroke_width=0)
 return a.crop(a.getbbox())
def math(s,pts):
 stream=BytesIO()
 with rc_context({'mathtext.fontset':'stix'}):
  math_to_image('$'+s+'$',stream,prop=FontProperties(size=pts),dpi=72*S,format='png')
 im=Image.open(stream).convert('RGBA')
 lum=Image.new('RGBA',im.size,'white');lum.alpha_composite(im)
 a=Image.fromarray(255-np.array(lum.convert('L')))
 return a.crop(a.getbbox())
def write(layer,mask,x,cy,color=(255,253,245),edge=1.4):
 pad=12*S
 a=Image.new('L',(mask.width+2*pad,mask.height+2*pad));a.paste(mask,(pad,pad))
 border=a.filter(ImageFilter.MaxFilter(2*round(edge*S)+1))
 group=Image.new('RGBA',a.size);ink=Image.new('RGBA',a.size,(19,21,24));ink.putalpha(border);group.alpha_composite(ink)
 ink=Image.new('RGBA',a.size,color);ink.putalpha(a);group.alpha_composite(ink)
 layer.alpha_composite(group,(int(S*x-pad),int(S*cy-mask.height/2-pad)))
def save(im,name,src):
 im=im.resize((1920,1080),Image.Resampling.LANCZOS);im.save(out/name)
 sample=Image.open(d/src).convert('RGBA');sample.alpha_composite(im);sample.thumbnail((960,540));sample.convert('RGB').save(d/(src+'.preview.jpg'),quality=94)
layer=Image.new('RGBA',size)
face=math(r'\mathrm{d}s^2=-c^2\,\mathrm{d}t^2+h^2\,\mathrm{d}\theta^2+\mathrm{d}r^2+r^2\,\mathrm{d}\varphi^2',50)
rim=math(r'\mathrm{d}s^2=-c^2\,\mathrm{d}t^2+h^2\,\mathrm{d}\theta^2+b^2\,\mathrm{d}\beta^2+(R+b\cos\beta)^2\,\mathrm{d}\varphi^2',50)
definition=math(r'b=a-h\cos\theta',46)
phi=math(r'\varphi',46)
legend=text('是圆盘的三维环向角坐标',33)
rightX=1880-max(phi.width/S+12+legend.width/S,definition.width/S)-30
assert 198+rim.width/S<rightX-25, (rim.width/S,rightX)
print('right column',rightX,'rim width',rim.width/S)
# A soft band keeps the white math legible over the bright desk lamp.
a=np.asarray([int(130*np.clip((y/S-113)/38,0,1)*np.clip((319-y/S)/46,0,1)) for y in range(size[1])],dtype='uint8')
shade=Image.new('RGBA',size,(14,18,20));shade.putalpha(Image.fromarray(a[:,None]).resize(size));layer.alpha_composite(shade)
for y,title,eq in [(178,'门面',face),(250,'门框',rim)]:
 write(layer,text(title,37,True),76,y,(250,224,162))
 write(layer,eq,198,y)
write(layer,phi,rightX,178)
write(layer,legend,rightX+phi.width/S+12,178)
write(layer,definition,rightX,250)
save(layer,'注释_三维门面与门框度规.png','src0_196.jpg')
layer=Image.new('RGBA',size);m=text('*紫黑斜线是束缚测地线区域',36,True)
write(layer,m,925-m.width/S,453,(222,151,255),2.6)
save(layer,'注释_紫黑斜线与束缚测地线.png','src1_385.jpg')
