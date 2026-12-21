from pathlib import Path
import json,math,os,subprocess as sp,sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from shot import w,prev,start,next_start,finish,base,e,nside
import graphics as g
from graphics import ff
from build import verify

media=w.parents[1]/'剪辑/视频'
clips=[
    [582,899,'第七节_穿越翻转门并贴近方块.mp4','第七节_跟随棋盘块穿越零厚翻转门.mp4',0],
    [899,next_start,'第七节_出口近景与曲率法向积分.mp4','第七节_翻转门曲率法向积分与通过时间.mp4',0],
    [next_start,finish,'第七节_偏心翻转门出口体素碎裂示意.mp4','',0],
    [next_start,finish,'第七节_体素碎裂示意_相对应力与场景参数.mov','',1]]
def share(row):
    a,b,name,_,alpha=row;p=w/name
    verify(p,b-a,alpha)
    if not (media/name).exists():os.link(p,media/name)
    assert os.path.samefile(media/name,p)
def key():
    layer=Image.new('RGBA',(356,114));d=ImageDraw.Draw(layer)
    layer.alpha_composite(g.line_image('相对应力（示意）',g.WHITE),(0,0))
    x0=6;x1=307;y=43
    d.rectangle((x0-1,y-1,x1,y+14),fill='black',outline='white')
    for j in range(x1-x0):
        level=j/(x1-x0-1);rgb=np.clip(1.5-np.abs(4*level-np.array([3,2,1])),0,1)
        d.line((x0+j,y,x0+j,y+12),fill=tuple(np.uint8(np.rint(rgb*255))))
    face=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23)
    for v,text in [(0,'0'),(.5,'0.5'),(1,'1')]:
        x=round(x0+v*(x1-x0-1));d.line((x,y+13,x,y+18),fill='white')
        d.text((x,y+20),text,font=face,anchor='mt',fill='white',stroke_width=2,stroke_fill='black')
    return layer
def overlays():
    row=clips[-1];keyart=key()
    tile=g.mathart(r'\lim_{h\to0^+}\,\Delta\tau(h)\,I(h)=C(x,v_{\mathrm{in}})',62,g.GOLD)
    with sp.Popen([ff,'-v','error','-y','-f','rawvideo','-s','1920x1080','-r','60','-pix_fmt','rgba','-i','-','-an','-vf','setsar=1','-c:v','qtrle','-pix_fmt','argb','-threads','2','-movflags','+faststart',w/row[2]],stdin=sp.PIPE) as p:
        for k in range(next_start,finish):
            im=g.band(k)
            g.place(im,tile,960,87,1-e(k,next_start,1251),.84)
            y=165
            for group in (['光速：299792458 m/s','相机四速：视作静态观者','频移：开','光路：零测地线'],['门对：R=2 m','a=0 m  h=0 m']):
                for txt in group:
                    g.over(im,g.line_image(txt,g.WHITE),(13,y),1);y+=32
                y+=8
            change=e(k,next_start,1245)
            g.over(im,g.line_image('方块：示踪质点',g.WHITE),(13,y),1-change)
            g.over(im,g.line_image('方块：体素',g.WHITE),(13,y),change)
            for i,txt in enumerate(['B 门绕距门心 3 m 的轴翻转','ω ≈ 0.133 rad/s']):
                g.over(im,g.line_image(txt,g.WHITE),(13,y+40+32*i),1)
            mix=e(k,1225,1280)*(1-e(k,1492,1560))
            g.over(im,keyart,(13,18),mix)
            p.stdin.write(im.tobytes())
        p.stdin.close();assert p.wait()==0
    share(row)
def videos():
    for row in clips[:3]:
        a,b,name,oldname,_=row
        if a<start:
            cmd=['-i',media/oldname,'-i',w/'scene.mp4']
            filt=f'[0:v]trim=end_frame={start-a},setpts=PTS-STARTPTS,setsar=1[p];[1:v]trim=end_frame={b-start},setpts=PTS-STARTPTS,setsar=1[q];[p][q]concat=n=2:v=1:a=0[v]'
        else:
            cmd=['-i',w/'scene.mp4'];filt=f'[0:v]trim=start_frame={a-start}:end_frame={b-start},setpts=PTS-STARTPTS,setsar=1[v]'
        sp.run([ff,'-v','error','-y',*cmd,'-filter_complex',filt,'-map','[v]','-an','-c:v','libx264','-crf','14','-preset','fast','-threads','6','-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',w/name],check=True)
        share(row)
def paths():
    (w/'edits.json').write_text(json.dumps([[base+a,base+b,name,before,v] for a,b,name,before,v in clips],ensure_ascii=False),'utf8')
if __name__=='__main__':{'hud':overlays,'video':videos,'edit':paths}[sys.argv[1]]()
