from contextlib import ExitStack
import json
import os
import subprocess as sp
import sys
from PIL import Image,ImageFilter
from run import *

sys.path.insert(0,str(w.parent/'chapter-seven-gravity-compare'))
import compose as style
from paper import Diagram,ease

style.w=w
root=w.parents[1]
media=root/'剪辑/视频'
source='第五节_竖轴转动与镜头环绕.mp4'
source_hud='v3.3场景参数/076302_第五节_竖轴转动与镜头环绕_场景参数_ee73c152.mov'
names=['第七节_路径积分与多值引力势.mp4','第七节_单值势的纸面数值解与力线.mp4',
       '第七节_势图虚焦接续自由落体.mp4','第七节_恢复连续加速下坠.mp4',
       '第七节_双门同步转动回放_第五节21分11秒.mov','第七节_持续下坠参数.mov']
win_end=clear+26
rows=[[start,negative,names[0],'',0],[negative,replay,names[1],'',0],
      [replay,clear,names[2],'',0],[clear,end,names[3],'',0],
      [replay,win_end,names[4],'',2],[clear,end,names[5],'',1]]


def paper_segments():
    diagram=Diagram()
    for a,b,name,_,_ in rows[:2]:
        with style.encoder(name,False,b-a) as dst:
            for f in range(a,b):
                dst.write(diagram.frame(f).tobytes())


def return_segments():
    # Both views keep moving during the replay. The camera was released in the previous shot.
    old=Diagram().cross
    dark=Image.new('RGB',old.size)
    for a,b,name,_,_ in rows[2:4]:
        with style.encoder(name,False,b-a) as dst:
            for f in range(a,b):
                k=f-replay
                with Image.open(w/'frames-frequency'/f'R{k:04}.jpg') as frame:
                    current=frame.convert('RGB')
                dissolve=ease(replay+29,replay+91,f)
                if dissolve<1:
                    current=Image.blend(old,current,dissolve)
                blur=ease(replay,replay+27,f)*(1-ease(clear,clear+31,f))
                if blur:
                    current=Image.blend(current.filter(ImageFilter.GaussianBlur(19*blur)),dark,.27*blur)
                dst.write(current.tobytes())


def overlay():
    # Use both original timeline layers at exactly 21:11:42; fit only this one camera move.
    n=win_end-replay
    encoded=w/'encoded-frequency';encoded.mkdir(exist_ok=True)
    filters=(f'[0:v][1:v]overlay=eof_action=pass,scale=1540:866:flags=lanczos,setsar=1,'
             f'settb=1/60000,setpts=PTS*{n-1}/381,framerate=fps=60:interp_start=0:interp_end=255:flags=0,'
             'tpad=stop_mode=clone:stop=4,format=rgb24,pad=1546:872:3:3:white,'
             'format=rgba,pad=1920:1080:187:104:color=black@0,'
             f'fade=t=in:s=3:n=24:alpha=1,fade=t=out:s={clear-replay}:n=25:alpha=1[out]')
    sp.run([style.ff,'-loglevel','error','-y','-i',media/source,'-i',media/source_hud,
            '-filter_complex_threads','3','-filter_complex',filters,'-map','[out]','-frames:v',str(n),
            '-an','-c:v','qtrle','-pix_fmt','argb','-g','120','-threads','4','-movflags','+faststart',encoded/names[4]],check=True)
    style.probe(encoded/names[4],n)
    header=style.hud(620).crop((0,0,1920,155))
    words=style.group([('光速：299792458 m/s',0),('相机四速：跟随实际位移',32),('频移：开',64),
                       ('光路：零测地线',96),('门对：R=2 m',136),('a=0.3 m  h=0.12 m',168)])
    hud=Image.new('RGBA',style.size);hud.alpha_composite(header)
    hud.alpha_composite(words,(13,165));hud.alpha_composite(style.resting,(13,373))
    with style.encoder(names[5],True,end-clear) as dst:
        full=hud.tobytes()
        for f in range(clear,end):
            dst.write(style.opacity(hud,ease(clear+30,clear+44,f)).tobytes() if f<clear+45 else full)


def publish():
    for a,b,name,_,v in rows:
        file=w/'encoded-frequency'/name
        style.probe(file,b-a)
        target=media/name
        if not target.exists():os.link(file,target)
        assert os.path.samefile(file,target)
    (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    template=(w.parent/'chapter-seven-gravity-compare/insert.jsx').read_text('utf-8-sig')
    template=template.replace('chapter-seven-gravity-compare',w.name).replace('第七节_无限下落_桌面叠化上下门.mp4','第七节_自由落体右推桌面黄蓝双线.mp4')
    template=template.replace('JSON.parse(file.read())',json.dumps(rows,ensure_ascii=False))
    (w/'insert.jsx').write_text(template,'utf-8-sig')
    proof=(w.parent/'chapter-seven-gravity-fall/proof.jsx').read_text('utf-8-sig')
    proof=proof.replace('chapter-seven-gravity-fall',w.name).replace('124471,124472,124555,124750,124902,124932',
                   '125133,125780,126363,127280')
    (w/'proof.jsx').write_text(proof,'utf-8-sig')


if __name__=='__main__':
    for mode in sys.argv[1:]:
        {'paper':paper_segments,'fall':return_segments,'overlay':overlay,'publish':publish}[mode]()
