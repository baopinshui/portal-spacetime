from contextlib import ExitStack, contextmanager
from io import BytesIO
from pathlib import Path
import json
import os
import subprocess as sp
import sys

from matplotlib import mathtext, rc_context
from matplotlib.font_manager import FontProperties
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from motion import w, root, seam, smooth, count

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
names=['第七节_匀加速双门与重力对照.mp4','第七节_重力箭头与等号.mov','第七节_引力演示小窗退场.mov']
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


common=group([('光速：299792458 m/s',0),('相机四速：视作静态观者',32),('频移：开',64),
              ('光路：零测地线',96),('门对：R=2 m',136),('a=0.3 m  h=0.12 m',168)])
moving=group([('双门向上匀加速',0),('向上加速度：9.8 m/s²',32)])
resting=group([('双门：静止',0)])
zero=math_sprite(r'$g=0$',46)
gravity=math_sprite(r'$g=9.8\,\mathrm{m/s^2}$',54)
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
            pane.alpha_composite(opacity(label,u),(47,47))
        take=smooth(k,441,478)
        if take:pane.alpha_composite(opacity(common,take),(13,165))
        pane.alpha_composite(opacity(resting,u),(13,165+round(208*take)))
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
    n=46
    source=library/'optozorax_引力演示_0035至0053.mp4'
    old=read_one(media/'第七节_无限下落_桌面叠化上下门.mp4',342)
    with ExitStack() as stack:
        dec=stack.enter_context(sp.Popen([ff,'-v','error','-ss','6.8','-i',source,'-frames:v',str(n),'-vf',
                    'scale=1540:866:flags=lanczos:in_color_matrix=bt709:in_range=tv:out_range=pc',
                    '-an','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=sp.PIPE))
        with encoder(names[2],True,n) as inset:
            for k in range(n):
                photo=Image.frombytes('RGB',(1540,866),dec.stdout.read(1540*866*3))
                layer=Image.new('RGBA',size)
                layer.paste(ImageOps.expand(photo,border=3,fill='white'),(187,104))
                inset.write(opacity(layer,1-smooth(k,0,n-1)).tobytes())
        if dec.wait():raise RuntimeError('inset source')
    with encoder(names[0],False,count) as video, encoder(names[1],True,count) as titles:
        for k in range(count):
            video.write(scene(k,old).tobytes())
            titles.write(hud(k).tobytes())
    rows=[[start,end,names[0],'',0],[start,start+n,names[2],'',2],[start,end,names[1],'',1]]
    for name in names:
        dest=media/name
        if dest.exists() and not os.path.samefile(w/name,dest):raise FileExistsError(dest)
        fresh=w/'encoded-frequency'/name
        for target in [w/name,dest]:
            pending=target.with_suffix('.frequency-ready'+target.suffix)
            os.link(fresh,pending)
            os.replace(pending,target)
        assert os.path.samefile(fresh,dest)
    (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    end_scene=library/'第七节_无限下落_重力侧静止双门.scene.json'
    end_scene.write_bytes((w/'rest.scene.json').read_bytes())
    install=(prior/'insert.jsx').read_text('utf-8-sig').replace(prior.name,w.name).replace('第七节_答案_桌面虚焦.mp4','第七节_无限下落_桌面叠化上下门.mp4')
    (w/'insert.jsx').write_text(install,'utf-8-sig')
    export=(prior/'preview.jsx').read_text('utf-8-sig').replace(prior.name,w.name).replace('123086',str(end)).replace('122743',str(start))
    (w/'preview.jsx').write_text(export,'utf-8-sig')


if __name__=='__main__':build()
