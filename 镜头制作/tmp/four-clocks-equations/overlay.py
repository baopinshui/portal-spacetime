from pathlib import Path
from subprocess import Popen, PIPE
from PIL import Image, ImageDraw, ImageFont
from matplotlib.mathtext import MathTextParser
from matplotlib.font_manager import FontProperties, findfont
import imageio_ffmpeg, numpy as np, sys, math

p=Path(__file__).resolve().parent
dest=Path('剪辑/视频/第四节_四钟时间等式与问号.mov')
start,end=40214,41537
# Render complete math expressions on a common baseline, then reveal at equality signs.
rows=[r'\mathrm{d}t_A=\mathrm{d}\tau_A=\mathrm{d}\tau_B=\mathrm{d}t_B/\gamma',
      r'\mathrm{d}t_B=\mathrm{d}t_A',r'\mathrm{d}t_A=\mathrm{d}t_A/\gamma']
scale=3; prop=FontProperties(size=50,math_fontfamily='stix')
agg,vec=MathTextParser('agg'),MathTextParser('path')
layers=[]
for n,expr in enumerate(rows):
    source='$'+expr+'$'
    ink=agg.parse(source,72*scale,prop)
    mask=Image.fromarray(np.asarray(ink.image)).resize((round(ink.width/scale),round(ink.height/scale)),Image.Resampling.LANCZOS)
    baseline=63+n*63
    starts=[0]
    if n==0:
        glyphs=vec.parse(source,72*scale,prop).glyphs
        starts.extend(round(x/scale)-3 for _,_,code,x,y in glyphs if code==ord('='))
    cues=([40214,40459,40598,40737],[41234],[41347])[n]
    for left,right,cue in zip(starts,starts[1:]+[mask.width],cues):
        piece=mask.crop((left,0,right,mask.height))
        sprite=Image.new('RGBA',piece.size,(255,253,247,255));sprite.putalpha(piece)
        layers.append((sprite,22+left,baseline-round((ink.height-ink.depth)/scale),cue,n))
width=22+layers[3][1]+layers[3][0].width
height=215
size=((width+1)//2*2,(height+1)//2*2)
def fade(frame,cue,span):
    v=max(0,min(1,(frame-cue)/span))
    return v*v*(3-2*v)
def mult(sprite,opacity):
    if opacity>=1:return sprite
    out=sprite.copy();out.putalpha(sprite.getchannel('A').point(lambda x:round(x*opacity)))
    return out
font=ImageFont.truetype(findfont(FontProperties(family='DejaVu Sans',weight='bold')),size=160*scale)
mark=Image.new('RGBA',(170*scale,180*scale))
ImageDraw.Draw(mark).text((85*scale,88*scale),'?',font=font,anchor='mm',fill=(255,223,125,255),stroke_width=4*scale,stroke_fill=(35,30,27,255))
mark=mark.resize((170,180),Image.Resampling.LANCZOS)
def render(g):
    canvas=Image.new('RGBA',size)
    amounts=[fade(g,c,25) for _,_,_,c,_ in layers]
    q=fade(g,41426,16)
    # Expand the backing with the line being spoken.
    right=38;bottom=83
    for (im,x,y,c,n),a in zip(layers,amounts):
        right=max(right,right+(max(right,x+im.width+21)-right)*fade(g,c,17))
        bottom=max(bottom,bottom+(max(bottom,83+n*63)-bottom)*fade(g,c,16))
    ImageDraw.Draw(canvas).rounded_rectangle((1,1,round(right),round(bottom)),radius=12,fill=(13,17,23,round(192*amounts[0])))
    for (im,x,y,c,n),a in zip(layers,amounts):
        if a:canvas.alpha_composite(mult(im,a*(1-.20*q)),(x,y))
    if q:
        canvas.alpha_composite(mult(mark,q),(round(width*.49-mark.width/2),14))
    return canvas
if '--still' in sys.argv:
    original=Image.open('tmp/four-clocks/pr41536.png').convert('RGBA')
    original.alpha_composite(render(41536),(54,48))
    original.thumbnail((960,540));original.convert('RGB').save(p/'layout.jpg',quality=94)
    sys.exit()
ff=imageio_ffmpeg.get_ffmpeg_exe()
args=[ff,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size',f'{size[0]}x{size[1]}','-framerate','60','-i','pipe:0','-an','-vf','format=argb,pad=1920:1080:54:48:color=black@0','-c:v','qtrle','-pix_fmt','argb','-movflags','+faststart',str(dest)]
with Popen(args,stdin=PIPE) as proc:
    last=None
    for g in range(start,end):
        key=tuple(round(fade(g,c,25),7) for _,_,_,c,_ in layers)+(round(fade(g,41426,16),7),)
        if key!=last:
            data=render(g).tobytes();last=key
        proc.stdin.write(data)
    proc.stdin.close()
    if proc.wait():raise RuntimeError('overlay encode failed')
print(dest,end-start)
