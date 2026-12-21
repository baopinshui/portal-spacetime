from contextlib import ExitStack, contextmanager
from io import BytesIO
from pathlib import Path
import json
import subprocess as sp
import sys

from matplotlib import mathtext, rc_context
from matplotlib.font_manager import FontProperties
from PIL import Image, ImageDraw, ImageFilter, ImageOps
w=Path(__file__).resolve().parent
root=w.parents[1]
from motion import seam,smooth,count

sys.path.insert(0,str(w.parent/'chapter-seven-red-wave'))
from production import ff,probe
sys.path.insert(0,str(w.parent/'film-parameter-overlay'))
from make import line_image

W,H=1920,1080
start=123086
end=start+count
size=(W,H)
prior=w.parent/'chapter-seven-gravity-intro'
media=root/'剪辑/视频'
library=root/'剪辑/分镜/无限下落'
names=['第七节_匀加速双门与重力对照_c5.mp4','第七节_重力箭头与等号_c5.mov','第七节_引力演示小窗退场.mov']
anchors=json.loads((w/'anchors.json').read_text('utf8'))
white=(255,255,255)


def math_sprite(tex,height):
    stream=BytesIO()
    with rc_context({'mathtext.fontset':'stix'}):
        mathtext.math_to_image(tex,stream,prop=FontProperties(size=34),dpi=250,format='png',color='black')
    # MathText writes a white page with black ink.
    mask=ImageOps.invert(Image.open(stream).convert('L'))
    mask=mask.crop(mask.getbbox())
    mask=mask.resize((round(mask.width*height/mask.height),height+0),Image.Resampling.LANCZOS)
    pad=5
    canvas=Image.new('L',(mask.width+2*pad,mask.height+2*pad))
    canvas.paste(mask,(pad,pad))
    tile=Image.new('RGBA',canvas.size,(25,27,30,0))
    tile.putalpha(canvas.filter(ImageFilter.MaxFilter(5)))
    ink=Image.new('RGBA',tile.size,'white')
    ink.putalpha(canvas)
    tile.alpha_composite(ink)
    return tile


def opacity(im,u):
    if u>=1:return im
    cp=im.copy()
    cp.putalpha(im.getchannel('A').point(lambda x:round(x*u)))
    return cp


def group(labels):
    items=[(line_image(label,white),y) for label,y in labels]
    panel=Image.new('RGBA',(max(im.width for im,y in items),max(y+im.height for im,y in items)))
    for im,y in items:panel.alpha_composite(im,(0,y))
    return panel


def parameters(camera):
    return group([('光速：5 m/s',0),('相机四速：'+camera,32),('频移：开',64),('光路：零测地线',96),
              ('门对：R=2 m',136),('a=0.3 m  h≈0.191 m',168)])
common=parameters('视作静态观者')
right_common=parameters('跟随实际位移')
different=group([('相机四速：跟随实际位移',0),('双门：静止',40)])
moving=group([('下门向上固有加速度：1 m/s²',0),('上门向上固有加速度：0.758 m/s²',32)])
resting=group([('双门：静止',0)])
zero=math_sprite(r'$g=0$',46)
gravity=math_sprite(r'$g_A=1\,\mathrm{m/s^2}$',45)
equals=math_sprite(r'$=$',33)
# Widen the mark without changing the typeface's thin-to-thick proportions.
equals=equals.resize((94,43),Image.Resampling.LANCZOS)


def hud(k):
    cut=seam(k)
    im=Image.new('RGBA',size)
    if k<555:
        left=Image.new('RGBA',(max(1,cut),H))
        x=0 if k<374 else cut-960
        u=smooth(k,37,63)
        if u>0:
            left.alpha_composite(opacity(common,u),(13+x,165))
            left.alpha_composite(opacity(moving,smooth(k,48,76)),(13+x,373))
            left.alpha_composite(opacity(zero,u),(54+x,66))
        im.alpha_composite(left)
    if k>114 and cut<W:
        pane=Image.new('RGBA',(W-cut,H))
        u=smooth(k,141,166)
        if u:
            label=Image.new('RGBA',(gravity.width+64,94))
            pen=ImageDraw.Draw(label)
            for col,shaft,edge in [((24,27,33,255),8,2),('white',4,0)]:
                pen.line((20,8,20,66),fill=col,width=shaft)
                pen.polygon([(20,79+edge),(10-edge,57-edge),(30+edge,57-edge)],fill=col)
            label.alpha_composite(gravity,(47,12))
            targetX,targetY=anchors[k]
            crop=480 if k<191 else cut/2
            pane.alpha_composite(opacity(label,u),(round(targetX-crop+72),round(targetY-92)))
        take=smooth(k,441,478)
        if take<1:pane.alpha_composite(opacity(different,u*(1-take)),(13,165))
        if take:
            pane.alpha_composite(opacity(right_common,take),(13,165))
            pane.alpha_composite(opacity(resting,take),(13,373))
        im.alpha_composite(pane,(cut,0))
    if 0<cut<W:
        lev=smooth(k,114,131)*(1-smooth(k,537,555))
        eq=smooth(k,173,196)*(1-smooth(k,337,363))
        pen=ImageDraw.Draw(im)
        margin=round(43*eq)
        for ww,pigment in [(5,(35,35,37,round(175*lev))),(2,(251,250,246,round(255*lev)))]:
            pen.line((cut,0,cut,H//2-margin),fill=pigment,width=ww)
            pen.line((cut,H//2+margin,cut,H),fill=pigment,width=ww)
        if eq:
            im.alpha_composite(opacity(equals,eq),(cut-equals.width//2,(H-equals.height)//2))
    return im


def native(side,k):
    with Image.open(w/'frames-frequency'/f'{side}{k:04}.jpg') as img:return img.convert('RGB')


def scene(k,old):
    cut=seam(k)
    out=Image.new('RGB',size)
    if cut>0:
        center=(W-cut)//2 if k<=374 else 480+(960-cut)
        lhs=native('L',k)
        out.paste(lhs.crop((center,0,center+cut,H)),(0,0))
    if cut<W:
        width=W-cut
        src=480 if k<191 else (W-width)//2
        rhs=native('R',k)
        out.paste(rhs.crop((src,0,src+width,H)),(cut,0))
    if k<60:
        fade=smooth(k,0,57)
        if fade==0:return old.copy()
        if fade<1:
            out=out.filter(ImageFilter.GaussianBlur(19*(1-fade)))
            out=Image.blend(old,out,fade)
    return out


@contextmanager
def encoder(name,alpha,n):
    folder=w/'encoded-frequency'
    folder.mkdir(exist_ok=True)
    dest=folder/name
    pix='rgba' if alpha else 'rgb24'
    args=['-vf','setsar=1','-c:v','qtrle','-pix_fmt','argb','-g','120'] if alpha else [
        '-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-crf','14',
        '-preset','fast','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-color_range','tv']
    with sp.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt',pix,'-s','1920x1080','-r','60','-i','pipe:0',
                   '-an',*args,'-threads','4','-movflags','+faststart',dest],stdin=sp.PIPE) as proc:
        yield proc.stdin
        proc.stdin.close()
        if proc.wait():raise RuntimeError(name)
    probe(dest,n)


def read_one(path,frame):
    raw=sp.check_output([ff,'-v','error','-ss',str(frame/60),'-i',path,'-frames:v','1','-vf',
                         'scale=in_color_matrix=bt709:in_range=tv:out_range=pc','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    return Image.frombytes('RGB',size,raw)


def build():
    old=read_one(media/'第七节_无限下落_桌面叠化上下门.mp4',342)
    with encoder(names[0],False,count) as video, encoder(names[1],True,count) as titles:
        for k in range(count):
            video.write(scene(k,old).tobytes())
            titles.write(hud(k).tobytes())

if __name__=='__main__':build()
