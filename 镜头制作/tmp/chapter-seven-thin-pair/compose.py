from pathlib import Path
import json,math,os,sys,subprocess as sp
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from scene import w,base,slide,slide_end,total,depart,e,scale,prev
import graphics as g
from graphics import ff,over,line_image
from build import verify
outdir=w.parents[1]/'剪辑/视频'
bounds=[0,slide,depart+1,total]
titles=['从碎块回到零厚翻转算例','左推软硬低速材料穿越零厚翻转门','低速软硬材料完全出门后跟随五秒']
white=g.WHITE
def name(i,alpha):return '第七节_'+titles[i]+('_场景参数与主应力色标.mov' if alpha else '_纯应力.mp4')
def nudge(k):return round(960*e(k,slide,slide_end))
@lru_cache(1)
def legend():
    im=Image.new('RGBA',(420,115));d=ImageDraw.Draw(im);im.alpha_composite(line_image('最大绝对主应力 / Pa',white),(0,0))
    x0,x1,y=9,331,41;d.rectangle([x0-1,y-1,x1,y+14],fill='black',outline='white')
    for j in range(x1-x0):
        c=np.clip(1.5-np.abs(4*j/(x1-x0-1)-np.array([3.,2.,1.])),0,1)
        d.line((x0+j,y,x0+j,y+12),fill=tuple(np.rint(255*c).astype('i')))
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
    for v in [0.,30.,60.,scale]:
        x=x0+v/scale*(x1-x0-1);d.line((x,y+13,x,y+17),fill='white')
        d.text((x,y+17),f'{v:.1f}' if v==scale else f'{v:g}',font=font,fill='white',stroke_width=2,stroke_fill='black',anchor='mt')
    return im
def panel(k,case,width):
    im=Image.new('RGBA',(width,1080));soft=case=='soft'
    # The incoming panel carries the shared information; keep it on the original picture until it is readable there.
    shared=1 if soft else 1-e(k,slide+30,slide_end)
    live=e(k,194,259)
    if shared:over(im,legend(),(13,18),live*shared)
    def line(text,y,a):over(im,line_image(text,white),(13,y),a)
    y=165
    for group in (['光速：299792458 m/s','相机四速：视作静态观者','频移：开','光路：零测地线'],['门对：R=2 m','a=0 m  h=0 m']):
        for text in group:line(text,y,shared);y+=32
        y+=8
    y=round(165+(y-165)*shared)
    line('方块：体素',y,1-live)
    line('方块：连续介质（软）' if soft else '方块：连续介质（硬）',y,live);y+=32
    if soft:
        material=[('密度 ρ：1000 kg/m³',1),('剪切模量 μ：180 Pa',1),('弛豫支路模量 μᵥ：100 Pa',1),('弛豫时间 τ：0.4 s',1)]
    else:
        material=[('密度 ρ：1000 kg/m³',shared),('剪切模量 μ：4.5 GPa',1),('弛豫支路模量 μᵥ：2.5 GPa',1),('弛豫时间 τ：0.4 s',shared)]
    for text,a in material:
        line(text,round(y),live*a);y+=32*live*a
    y+=8
    line('B 门绕距门心 3 m 的轴翻转',round(y),shared)
    line('ω ≈ 0.133 rad/s',round(y)+32,shared)
    val='91.3' if soft else '32.5'
    # The fitted peak is for the entire production trajectory, including internal material points.
    line('全程峰值：'+val+' Pa',106,e(k,953,993))
    return im
def hud(k):
    l=nudge(k);im=Image.new('RGBA',(1920,1080));im.alpha_composite(panel(k,'hard',1920-l),(l,0))
    if l:im.alpha_composite(panel(k,'soft',960),(l-960,0))
    return im
def link(i,alpha):
    file=name(i,alpha);src=w/file;verify(src,bounds[i+1]-bounds[i],alpha)
    if not (outdir/file).exists():os.link(src,outdir/file)
    assert os.path.samefile(src,outdir/file)
def genhud():
    for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
        with sp.Popen([ff,'-v','error','-y','-f','rawvideo','-s','1920x1080','-r','60','-pix_fmt','rgba','-i','-','-an','-vf','setsar=1','-pix_fmt','argb','-c:v','qtrle','-threads','2','-movflags','+faststart',w/name(i,1)],stdin=sp.PIPE) as p:
            for k in range(a,b):p.stdin.write(hud(k).tobytes())
            p.stdin.close();assert p.wait()==0
        link(i,1);print('HUD',a,b,flush=True)
def footage():
    for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
        inputs=['-i',w/'hard.mp4']
        filt=f'[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,setsar=1[h]'
        out='h'
        if a>=slide:
            inputs+=['-i',w/'soft.mp4']
            x=f'min(1,(t*60+{a-slide})/{slide_end-slide})'
            l=f'(960*pow({x},3)*(10-15*{x}+6*pow({x},2)))'
            filt+=f';[1:v]trim=start_frame={a-slide}:end_frame={b-slide},setpts=PTS-STARTPTS,setsar=1,drawbox=x=iw-2:y=0:w=2:h=ih:c=0xdddddd:t=fill[s]'
            if a>=slide_end:
                filt+=';[h]crop=960:1080:480:0[r];[s][r]hstack[out]'
            else:
                filt+=f";[h]split=2[back][h2];[back][h2]overlay=x='{l}/2':y=0[r];[r][s]overlay=x='{l}-960':y=0[out]"
            out='out'
        sp.run([ff,'-v','error','-y',*inputs,'-filter_complex',filt,'-map','['+out+']','-an','-r','60','-frames:v',str(b-a),'-c:v','libx264','-crf','14','-preset','fast','-threads','6','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',w/name(i,0)],check=True)
        link(i,0);print('Video',a,b,flush=True)
def edits():
    rows=[[base+a,base+b,name(i,v),'',v] for i,(a,b) in enumerate(zip(bounds,bounds[1:])) for v in (0,1)]
    (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
if __name__=='__main__':{'hud':genhud,'video':footage,'edit':edits}[sys.argv[1]]()

