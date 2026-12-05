from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from fontTools.ttLib import TTFont
fontpath='C:/Windows/Fonts/msyhbd.ttc'
assert TTFont(fontpath,fontNumber=0)['name'].getDebugName(6)=='MicrosoftYaHei-Bold'
text='*可见门附近的测地线还是直线'
m=4; font=ImageFont.truetype(fontpath,42*m,index=0)
im=Image.new('RGBA',(1920*m,1080*m));d=ImageDraw.Draw(im)
bounds=d.textbbox((0,0),text,font=font,stroke_width=3*m)
x=round(1515*m-(bounds[0]+bounds[2])/2);y=round(545*m-(bounds[1]+bounds[3])/2)
d.text((x,y),text,font=font,fill='white',stroke_width=round(2.5*m),stroke_fill='black')
dest=Path('剪辑/视频/注释_门附近的测地线.png')
assert not dest.exists()
im.resize((1920,1080),Image.Resampling.LANCZOS).save(dest)
