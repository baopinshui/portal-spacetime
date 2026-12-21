import math
import subprocess
import sys
import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from build import w,root,start,show,end,assets

video=root/'剪辑/视频'

def photos():
    # Include the antialiasing around the white borders. Subtitle pixels sit below the stack.
    mask=Image.new('L',(1920,1080))
    draw=ImageDraw.Draw(mask)
    for x,y,scale,angle in [(612,388,.70,-8),(1280,379,.69,7.5),(1001,624,.66,-3.5)]:
        dx=1304*scale/2+1.5;dy=872*scale/2+1.5
        co=math.cos(math.radians(angle));si=math.sin(math.radians(angle))
        points=[(x+co*u-si*v,y+si*u+co*v) for u,v in [(-dx,-dy),(dx,-dy),(dx,dy),(-dx,dy)]]
        draw.polygon(points,fill=255)
    mark=Image.open(video/'第六节_非惯性门回顾红叉.png').convert('RGBA').getchannel('A')
    xm=Image.new('L',mask.size);xm.paste(mark,(628,167))
    arr=np.maximum(np.asarray(mask),np.asarray(xm))
    assert np.max(arr[950:])==0
    im=Image.open(w/'join.png').convert('RGBA');im.putalpha(Image.fromarray(arr))
    im.save(video/assets[2])

def formula():
    # Reuse the metric graphic's math renderer, font, shadows, tint and frame.
    code=(w.parent/'chapter-five-full-metric/make.py').read_text('utf8')
    ns={'__file__':str(w/'media.py')}
    exec(code[:code.index('math(960,95,')],ns)
    layer=ns['layer'];eq=ns['math'];label=ns['label'];paint=ns['paint']
    def note(x,y,words):
        font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size=66)
        mask=Image.new('L',(3350,120));ImageDraw.Draw(mask).text((4,0),words,font=font,fill=255)
        mask=mask.crop(mask.getbbox());mask=mask.resize(tuple(round(n/2) for n in mask.size),Image.Resampling.LANCZOS)
        paint(mask,x,y,True,ns['ink'])
    label(155,139,'切向动量守恒')
    eq(960,254,r'\lim_{h\to 0}\!\left(\boldsymbol{p}_{\parallel,\,\mathrm{out}}-\boldsymbol{p}_{\parallel,\,\mathrm{in}}\right)=\boldsymbol{0}',79,True)
    note(960,373,'沿门面的两个切向分量，按两端的拼接方向对齐。')
    label(155,494,'有效势守恒')
    eq(960,586,r'\mathcal{E}_{\mathrm{out}}=\mathcal{E}_{\mathrm{in}}',83,True)
    eq(960,692,r'\mathcal{E}=-p_\tau=(1+\boldsymbol{\alpha}\cdot\boldsymbol{\rho})\,E-\boldsymbol{\Omega}\cdot(\boldsymbol{\rho}\times\boldsymbol{p})\qquad(c=1)',67,True,1610)
    from matplotlib.font_manager import findfont,FontProperties
    han=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',66)
    ital=ImageFont.truetype(findfont(FontProperties(family='STIXGeneral',style='italic')),76)
    bold=ImageFont.truetype(findfont(FontProperties(family='STIXGeneral',style='italic',weight='bold')),76)
    line=Image.new('L',(3500,140));pen=ImageDraw.Draw(line);x=3
    for font,text in [(han,'门心瞬时共动系中，'),(ital,'E'),(han,' 为能量，'),(bold,'p'),(han,' 为动量，'),
                      (bold,'ρ'),(han,' 为相对门心的位置。')]:
        pen.text((x,100),text,anchor='ls',font=font,fill=255)
        x+=pen.textlength(text,font=font)
    line=line.crop(line.getbbox());line=line.resize(tuple(round(n/2) for n in line.size),Image.Resampling.LANCZOS)
    paint(line,960,790,True,ns['ink'])
    note(960,869,'两端的固有加速度和固有角速度恒定时，对任意门厚成立。')
    ImageDraw.Draw(layer).rectangle((7,7,1912,1072),outline=(252,252,251,255),width=5)
    layer.save(video/assets[3])
    f=w/'delivery/f0490.jpg'
    if not f.exists():f=w/'scout/f0490.jpg'
    with Image.open(f) as plate:
        out=Image.alpha_composite(plate.convert('RGBA').resize(layer.size),layer)
        out.convert('RGB').resize((1040,585),Image.Resampling.LANCZOS).save(w/'公式排版.jpg',quality=94)

def encode(index):
    a,b,name=[(start,show,assets[0]),(show,end,assets[1])][index]
    assert (w/'delivery'/f'f{b-start-1:04d}.jpg').exists()
    dest=video/name
    assert not dest.exists()
    path=w/name
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60',
        '-start_number',str(a-start),'-i',str(w/'delivery/f%04d.jpg'),'-frames:v',str(b-a),'-an',
        '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
        '-c:v','libx264','-threads','8','-preset','fast','-crf','16','-pix_fmt','yuv420p','-color_range','tv',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','120','-movflags','+faststart',str(path)],check=True)
    cap=cv2.VideoCapture(str(path))
    assert [cap.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60]
    cap.release();path.replace(dest)

if __name__=='__main__':
    if sys.argv[1]=='art':photos();formula()
    else:encode(int(sys.argv[1]))
