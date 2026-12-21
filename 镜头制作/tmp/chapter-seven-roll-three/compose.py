from pathlib import Path
from contextlib import ExitStack
import json,os,subprocess as sp,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont

w=Path(__file__).resolve().parent;root=w.parents[1]
sys.path.insert(0,str(w.parent/'film-parameter-overlay'))
from make import ff,line_image
plan=json.loads((w/'timing.json').read_text())
cases=list(plan['cases']);push=plan['push'];total=plan['frames']
meta=[json.loads((root/'examples/extended-results'/f'{case}.metadata.json').read_text()) for case in cases]
hard=json.loads((root/'rebuild-11/highres/hardroll/results/hard_p16_dt480/summary.json').read_text())
title='第七节_滚转门三种介质_A门轴线上方出射'
base=116971
white=(255,255,255)
size=(1920,1080)

def offset(k):
    t=min(1,k/(push-1));return round(1080*(1-t**3*(10-15*t+6*t*t)))

def hud():
    layer=Image.new('RGBA',size);pen=ImageDraw.Draw(layer)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',20)
    for i,m in enumerate(meta):
        x=i*640+49;y=64;bw=243
        unit='(ρ₀c²)' if i==0 else 'Pa'
        layer.alpha_composite(line_image('等效应力 / '+unit,white),(x-4,23))
        pen.rectangle((x-1,y-1,x+bw,y+13),fill='white',outline='black')
        for j in range(bw):
            col=np.clip(1.5-np.abs(4*j/(bw-1)-np.array([3,2,1])),0,1)
            pen.line((x+j,y,x+j,y+11),fill=tuple(np.rint(255*col).astype(int)))
        for t in (0,.5,1):
            num=t*m['maxStress'];label=('0' if t==0 else f'{num:.4f}' if i==0 else f'{num:.2f}')
            pen.text((x+t*(bw-1),y+14),label,font=font,anchor='mt',fill='white',stroke_width=2,stroke_fill='black')
    law=meta[0]['sourceConfig']['parameters']['params'];soft=meta[1]['sourceConfig']['parameters']['params']
    rho=hard['density_kg_m3']
    groups=[
        [['光速：1 m/s','相机四速：视作静态观者','频移：开','光路：零测地线'],
         ['门对：R=2 m','a=0.3 m  h≈0.191 m'],
         ['方块：连续介质',f'剪切模量 μ：{law["mu"]:g} ρ₀c²',f'弛豫支路模量 μᵥ：{law["muv"]:g} ρ₀c²',f'弛豫时间 τ：{law["relax"]:g} s'],
         ['B 门绕门面法向滚转','ω ≈ 0.25 rad/s']],
        [['光速：299792458 m/s'],['方块：连续介质（软）',f'密度 ρ：{rho:g} kg/m³',f'剪切模量 μ：{rho*soft["mu"]:g} Pa',f'弛豫支路模量 μᵥ：{rho*soft["muv"]:g} Pa']],
        [['方块：连续介质（硬）',f'剪切模量 μ：{rho*hard["mu_over_rho"]/1e9:g} GPa',f'弛豫支路模量 μᵥ：{rho*hard["muv_over_rho"]/1e9:g} GPa']]
    ]
    for i,entries in enumerate(groups):
        y=165
        for group in entries:
            for label in group:
                layer.alpha_composite(line_image(label,white),(640*i+13,y));y+=32
            y+=8
    return layer

def encode(path,images,alpha=False):
    pix='rgba' if alpha else 'rgb24'
    args=(['-c:v','qtrle','-pix_fmt','argb','-threads','2','-vf',f'tpad=stop_mode=clone:stop={total-push}'] if alpha else
          ['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-c:v','libx264','-crf','15','-preset','fast','-threads','6','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709'])
    temp=path.with_name(path.stem+'.pending'+path.suffix)
    p=sp.Popen([ff,'-v','error','-y','-f','rawvideo','-pix_fmt',pix,'-s','1920x1080','-r','60','-i','-','-an',*args,'-frames:v',str(total),'-movflags','+faststart',temp],stdin=sp.PIPE)
    try:
        for im in images:p.stdin.write(im.tobytes())
    finally:p.stdin.close();result=p.wait()
    if result:raise RuntimeError(str(path))
    os.replace(temp,path)

def labels():
    layer=hud()
    for k in range(push):
        im=Image.new('RGBA',size);im.paste(layer,(0,offset(k)));yield im

def picture():
    with ExitStack() as stack:
        readers=[]
        for case in cases:
            p=sp.Popen([ff,'-v','error','-threads','2','-i',w/(case+'.mp4'),'-vf','scale=in_color_matrix=bt709:out_range=pc','-f','rawvideo','-pix_fmt','rgb24','-threads','1','-'],stdout=sp.PIPE)
            stack.callback(p.wait);stack.callback(p.stdout.close);readers.append(p.stdout)
        for k in range(total):
            panel=Image.new('RGB',size)
            for i,r in enumerate(readers):
                panel.paste(Image.frombytes('RGB',(640,1080),r.read(640*1080*3)),(640*i,0))
            d=ImageDraw.Draw(panel)
            for x in (640,1280):d.rectangle((x-1,0,x,1079),fill=(228,228,228))
            y=offset(k)
            if not y:yield panel;continue
            frame=Image.new('RGB',size)
            with Image.open(w/'desk-tail'/f'{k:04}.jpg') as desk:frame.paste(desk,(0,y-1080))
            frame.paste(panel,(0,y));yield frame

def assemble():
    rows=[]
    for track,ext,images in [(0,'.mp4',picture()),(1,'_场景参数.mov',labels())]:
        path=w/(title+ext);encode(path,images,track==1)
        s=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-count_frames','-show_streams','-of','json',path]))['streams'][0]
        assert (s['width'],s['height'],s['avg_frame_rate'],int(s['nb_read_frames']))==(1920,1080,'60/1',total)
        if track:assert s['pix_fmt']=='argb'
        dest=root/'剪辑/视频'/path.name
        if not dest.exists():os.link(path,dest)
        assert os.path.samefile(path,dest)
        rows.append([track,base,base+total,path.name])
    (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')

if __name__=='__main__':assemble()
