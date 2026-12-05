from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter,ImageFont
import subprocess
d=Path(__file__).parent
media=Path('剪辑/视频')
base=Image.open(media/'第四节_B门经过_横向俯视定格_弱反光.png').convert('RGBA')
base.alpha_composite(Image.open(d/'marks.png').convert('RGBA'))
base=base.convert('RGB')
# Blur and dim the preceding image together, keeping the previous scene at the exact cut.
n=504
ff='D:/Flowframes/FlowframesData/pkgs/av/ffmpeg.exe'
def render_background():
    args=[ff,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','60','-i','pipe:0',
          '-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','6','-crf','15','-preset','veryfast',
          '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(media/'第四节_和乐定义_俯视虚化背景.mp4')]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as enc:
        for k in range(n):
            if k<=36:
                u=k/36
                t=u*u*(3-2*u)
                bg=base.filter(ImageFilter.GaussianBlur(28*t)) if k else base
                bg=Image.blend(bg,Image.new('RGB',bg.size,(11,17,24)),.70*t)
                frame=bg.tobytes()
            enc.stdin.write(frame)
        enc.stdin.close()
        if enc.wait():raise RuntimeError('背景编码失败')
    return bg

def make_type():
    layer=Image.new('RGBA',base.size)
    draw=ImageDraw.Draw(layer)
    fonts=Path('C:/Windows/Fonts')
    def text_at(label,face,size,y,color):
        f=ImageFont.truetype(str(fonts/face),size)
        x0,y0,x1,y1=draw.textbbox((0,0),label,font=f)
        draw.text((960-(x0+x1)/2,y-(y0+y1)/2),label,font=f,fill=color)
    text_at('和乐','STZHONGS.TTF',146,355,'#FFFBF2')
    text_at('Holonomy','georgiai.ttf',68,492,'#F3D9A3')
    text_at('沿闭合路径平行输运一周所得到的变换。','msyh.ttc',52,677,'#FCFAF4')
    layer.save(media/'第四节_和乐定义_中英文与释义.png')
    return layer
card=make_type()
bg=render_background().convert('RGBA')
bg.alpha_composite(card)
bg.convert('RGB').resize((960,540),Image.Resampling.LANCZOS).save(d/'layout.jpg',quality=94)
