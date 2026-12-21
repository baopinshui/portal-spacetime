from pathlib import Path
import json
import os
import subprocess as sp
import sys
from contextlib import contextmanager

from PIL import Image, ImageFilter, ImageOps

work=Path(__file__).resolve().parent
previous=work.parent/'chapter-seven-solved'
sys.path.insert(0,str(work.parent/'chapter-seven-red-wave'))
from production import ff, probe, root

start,end=122743,123086
span=end-start
new_start=25
fade_end=21
size=(1920,1080)
media=root/'剪辑/视频'
library=root/'剪辑/分镜/无限下落'
names=['第七节_无限下落_桌面叠化上下门.mp4','第七节_无限下落_答案小窗淡出.mov','第七节_无限下落_引力演示小窗.mov']
src=library/'optozorax_引力演示_0035至0053.mp4'


def ease(x):
    x=max(0,min(1,x))
    return x**3*(10-15*x+6*x*x)


def gain(image,opacity):
    out=image.copy()
    out.putalpha(out.getchannel('A').point(lambda a:round(a*opacity)))
    return out


def decoded_frame(path,k,alpha):
    fmt='rgba' if alpha else 'rgb24'
    filters=[] if alpha else ['-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc']
    data=sp.check_output([ff,'-v','error','-ss',str(k/60),'-i',path,'-frames:v','1',*filters,'-f','rawvideo','-pix_fmt',fmt,'-'])
    return Image.frombytes('RGBA' if alpha else 'RGB',size,data)


@contextmanager
def encoder(name,alpha,active,count):
    path=work/name
    if (media/name).exists():raise FileExistsError(name)
    filters=['setsar=1']
    if count>active:filters.append(f'tpad=stop_mode=clone:stop={count-active}')
    if alpha:codec=['-c:v','qtrle','-pix_fmt','argb','-g','120']
    else:
        filters.insert(0,'scale=in_range=pc:out_range=tv:out_color_matrix=bt709')
        codec=['-c:v','libx264','-crf','14','-preset','fast','-pix_fmt','yuv420p',
               '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv']
    args=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgba' if alpha else 'rgb24','-s','1920x1080',
          '-framerate','60','-i','pipe:0','-an','-vf',','.join(filters),*codec,'-threads','5','-movflags','+faststart',path]
    with sp.Popen(args,stdin=sp.PIPE) as proc:
        yield proc.stdin
        proc.stdin.close()
        if proc.wait():raise RuntimeError(path)
    probe(path,count)


def build():
    library.mkdir(parents=True,exist_ok=True)
    if not src.exists():os.link(work/'原片_0035至0053.mp4',src)
    probe(src,1080)
    scene=json.loads((work/'end.scene.json').read_text('utf8'))
    a,b=scene['mouths'][:2]
    floor=next(o for o in scene['objects'] if o['id']=='ground')['position'][1]
    assert abs(a['center'][1]-scene['params']['a']-floor-.02)<1e-8
    assert abs(b['center'][1]-a['center'][1]-4*scene['params']['R'])<1e-8
    (library/'第七节_无限下落_上下门初态.scene.json').write_text(json.dumps(scene,ensure_ascii=False,indent=2),'utf8')
    # The previous three timeline layers reach the cut at these exact frames.
    desk=decoded_frame(media/'第七节_答案_桌面虚焦.mp4',290,False)
    image=decoded_frame(media/'第七节_答案_optozorax原片_白框.mov',290,True)
    stamp=decoded_frame(media/'第七节_答案_四分之一处落印.mov',217,True)
    image.alpha_composite(stamp)
    target=Image.open(work/'native-end.png').convert('RGB').filter(ImageFilter.GaussianBlur(19))
    target=Image.blend(target,Image.new('RGB',size),.27)
    with encoder(names[0],False,66,span) as dst:
        for k in range(66):
            dst.write(Image.blend(desk,target,ease(k/65)).tobytes())
    with encoder(names[1],True,fade_end+1,fade_end+1) as dst:
        for k in range(fade_end+1):dst.write(gain(image,1-ease(k/fade_end)).tobytes())
    # Keep the author's native 60 Hz cadence throughout the second window.
    count=span-new_start
    params=[ff,'-v','error','-ss','1.5','-i',src,'-frames:v',str(count),'-vf',
            'scale=1540:866:flags=lanczos:in_color_matrix=bt709:in_range=tv:out_range=pc',
            '-an','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    with sp.Popen(params,stdout=sp.PIPE) as reader,encoder(names[2],True,count,count) as dst:
        for k in range(count):
            photo=Image.frombytes('RGB',(1540,866),reader.stdout.read(1540*866*3))
            layer=Image.new('RGBA',size)
            layer.paste(ImageOps.expand(photo,border=3,fill='white'),(187,104))
            if k<28:layer=gain(layer,ease(k/28))
            dst.write(layer.tobytes())
        if reader.wait():raise RuntimeError('原片解码失败')
    for name in names:os.link(work/name,media/name)
    rows=[[start,end,names[0],'',0],[start,start+fade_end+1,names[1],'',1],[start+new_start,end,names[2],'',1]]
    (work/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    jsx=(previous/'insert.jsx').read_text('utf-8-sig').replace(previous.name,work.name)
    jsx=jsx.replace('第七节_凝胶回弹与红砂岩碎裂_修订_粒子.mp4','第七节_答案_桌面虚焦.mp4')
    (work/'insert.jsx').write_text(jsx,'utf-8-sig')
    jsx=(previous/'preview.jsx').read_text('utf-8-sig')
    jsx=jsx.replace('122743',str(end)).replace('122452',str(start)).replace(previous.name,work.name).replace('review-opto.mp4','review.mp4')
    (work/'preview.jsx').write_text(jsx,'utf-8-sig')


if __name__=='__main__':build()
