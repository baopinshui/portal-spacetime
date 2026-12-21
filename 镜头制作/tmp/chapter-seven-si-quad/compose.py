import io
import json
import os
import subprocess as sp
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'film-parameter-overlay'))
from make import ff, line_image

plan=json.loads((w/'timing.json').read_text())
turn,push,steps=[plan[key] for key in ('turn','push','frames')]
fade_a,fade_b=[plan[key] for key in ('blend_in','blend_out')]
names=[
    '第七节_门外左转回到非相对论初态',
    '第七节_硬介质从下方推入',
    '第七节_有厚度翻转门软硬介质四机位',
]
video=['-an','-vf','setsar=1','-c:v','libx264','-crf','15','-preset','fast','-threads','4','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart']
rgba=['-an','-c:v','qtrle','-threads','2','-pix_fmt','argb','-movflags','+faststart']
old=Image.open(w.parent/'chapter-seven-center-split/分屏参数.png').convert('RGBA')
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
white=(255,255,255)
orange=(255,157,57)
clear=(0,0,0,0)

def run(args):
    sp.run([ff,'-v','error','-y',*args],check=True)

def smooth(x):
    u=float(np.clip(x,0,1))
    return u**3*(10-15*u+6*u*u)

def image_at(file,k):
    b=sp.check_output([ff,'-v','error','-ss',f'{k/60:.9f}','-i',file,'-frames:v','1','-f','image2pipe','-vcodec','png','-'])
    return Image.open(io.BytesIO(b)).convert('RGB')

def encode_images(dest,images,alpha=False):
    encoder=sp.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgba' if alpha else 'rgb24','-s','1920x1080','-r','60','-i','-',*(rgba if alpha else video),str(dest)],stdin=sp.PIPE)
    try:
        for im in images:
            encoder.stdin.write(im.tobytes())
    finally:
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError(dest)

def make_legend(im,limit,y=0):
    im.alpha_composite(line_image('等效应力 / Pa',white),(45,y+23))
    d=ImageDraw.Draw(im)
    x=49;h=y+64;bw=243
    d.rectangle((x-1,h-1,x+bw,h+13),fill='white',outline='black')
    for j in range(bw):
        col=np.clip(1.5-np.abs(4*j/(bw-1)-np.array([3,2,1])),0,1)
        d.line((x+j,h,x+j,h+11), fill=tuple(np.rint(255*col).astype(int)))
    for s in (0,.5,1):
        d.text((x+s*(bw-1),h+14),f'{s*limit:.2f}' if s else '0',font=font,anchor='mt',fill='white',stroke_width=2,stroke_fill='black')

def metadata(case):
    return json.loads((w.parents[1]/'examples/extended-results'/(case+'_center.metadata.json')).read_text())

soft,hard=metadata('soft'),metadata('hard')
law=soft['sourceConfig']['parameters']['params']
stiff=hard['sourceSummary']
density=stiff['density_kg_m3']
soft_groups=[
    ['光速：299792458 m/s','相机四速：视作静态观者','频移：开','光路：零测地线'],
    ['门对：R=2 m','a=0.3 m  h≈0.191 m'],
    ['方块：连续介质（软）',f'密度 ρ：{density:g} kg/m³',f'剪切模量 μ：{density*law["mu"]:g} Pa',f'弛豫支路模量 μᵥ：{density*law["muv"]:g} Pa',f'弛豫时间 τ：{law["relax"]:g} s'],
    ['B 门绕距门心 3 m 的轴翻转','ω ≈ 0.133 rad/s'],
]
hard_lines=['方块：连续介质（硬）',f'剪切模量 μ：{density*stiff["mu_over_rho"]/1e9:g} GPa',f'弛豫支路模量 μᵥ：{density*stiff["muv_over_rho"]/1e9:g} GPa']

def labels(anchor=165,hot=0,follow=True):
    im=Image.new('RGBA',(1920,1080),clear)
    make_legend(im,soft['maxStress'])
    y=anchor
    for group in soft_groups:
        for label in group:
            flash=hot if label.startswith(('光速','剪切模量','弛豫支路模量')) else 0
            col=tuple(round(a+(b-a)*flash) for a,b in zip(white,orange))
            im.alpha_composite(line_image(label,col),(13,y))
            y+=32
        y+=8
    if follow:im.alpha_composite(line_image('相机四速：跟随实际位移',white),(973,anchor+32))
    return im

def hard_hud():
    im=Image.new('RGBA',(1920,540),clear)
    make_legend(im,hard['maxStress'])
    for i,label in enumerate(hard_lines):
        im.alpha_composite(line_image(label,white),(13,102+32*i))
    return im

def reset_hud():
    change=round((fade_a+fade_b)/2)
    for k in range(turn):
        if k<change:
            im=old.copy()
            if k>=fade_a:
                draw=ImageDraw.Draw(im);draw.rectangle((9,165,310,196),fill=clear)
                p=smooth((k-fade_a)/10)
                color=tuple(round(a+(b-a)*p) for a,b in zip(white,orange))
                im.alpha_composite(line_image('光速：1 m/s',color),(13,165))
        else:
            im=labels(165,1-smooth((k-fade_b)/30),False)
        yield im

def slide_hud(hard_layer):
    for k in range(push):
        s=smooth(k/(push-1))
        boundary=1080-round(540*s)
        layer=labels(round(165-65*s),follow=False)
        diff=line_image('相机四速：跟随实际位移',white).copy()
        diff.putalpha(diff.getchannel('A').point(lambda a:round(a*s)))
        layer.alpha_composite(diff,(973,round(165-65*s)+32))
        im=Image.new('RGBA',layer.size,clear)
        im.paste(layer.crop((0,0,1920,boundary)),(0,0))
        im.alpha_composite(hard_layer,(0,boundary))
        yield im

def assemble():
    input_args=[]
    for case in ('rel','soft'):
        for cam in ('exit','entry'):
            input_args+=['-i',w/f'reset-{case}_{cam}.mp4']
    filters=[]
    for i in range(4):
        filters.append(f'[{i}:v]crop=960:1080:480:0[p{i}]')
    for i in (0,2):
        filters.append(f'[p{i}][p{i+1}]hstack,setsar=1[g{i}]')
    filters.append(f'[g0][g2]xfade=transition=fade:duration={(fade_b-fade_a)/60:.9f}:offset={fade_a/60:.9f},drawbox=x=959:y=0:w=2:h=ih:color=white@0.85:t=fill,setsar=1[v]')
    movie_params=[arg for arg in video];del movie_params[1:3]
    run([*input_args,'-filter_complex',';'.join(filters),'-map','[v]','-r','60','-frames:v',str(turn),*movie_params,w/(names[0]+'.mp4')])
    encode_images(w/(names[0]+'_参数.mov'),reset_hud(),True)
    args=[]
    for case in ('soft','hard'):
        for cam in ('exit','entry'):
            args+=['-i',w/f'{case}-{cam}-quadrant.mp4']
    run([*args,'-filter_complex','[0:v][1:v]hstack[top];[2:v][3:v]hstack[bot];[top][bot]vstack,drawbox=x=959:y=0:w=2:h=ih:color=white@0.85:t=fill,drawbox=x=0:y=539:w=iw:h=2:color=white@0.85:t=fill,setsar=1[v]','-map','[v]','-r','60','-frames:v',str(steps),*movie_params,w/(names[2]+'.mp4')])
    last=image_at(w/(names[0]+'.mp4'),turn-1)
    initial=image_at(w/(names[2]+'.mp4'),0)
    def slide():
        for k in range(push):
            d=round(540*smooth(k/(push-1)))
            im=Image.new('RGB',last.size)
            im.paste(last.crop((0,d//2,1920,d//2+1080-d)),(0,0))
            if d:
                im.paste(initial.crop((0,540,1920,540+d)),(0,1080-d))
                ImageDraw.Draw(im).line((0,1080-d,1919,1080-d),fill=(236,236,236),width=2)
            yield im
    encode_images(w/(names[1]+'.mp4'),slide())
    hard_layer=hard_hud()
    encode_images(w/(names[1]+'_参数.mov'),slide_hud(hard_layer),True)
    quad_hud=labels(100)
    quad_hud.alpha_composite(hard_layer,(0,540))
    quad_hud.save(w/'quad-hud.png')
    run(['-loop','1','-framerate','60','-i',w/'quad-hud.png','-frames:v',str(steps),*rgba,w/(names[2]+'_参数.mov')])
    edits=[]
    start=114153
    for name,count in zip(names,(turn,push,steps)):
        for v,suffix in enumerate(('.mp4','_参数.mov')):
            path=w/(name+suffix)
            meta=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-show_streams','-of','json',str(path)]))['streams'][0]
            assert (meta['width'],meta['height'],meta['avg_frame_rate'],int(meta['nb_frames']))==(1920,1080,'60/1',count),(path,meta)
            if v:assert meta['pix_fmt']=='argb'
            final=w.parents[1]/'剪辑/视频'/path.name
            if not final.exists():os.link(path,final)
            assert os.path.samefile(path,final)
            edits.append([v,start,start+count,final.name])
        start+=count
    (w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
    print(edits)

if __name__=='__main__':
    assemble()
