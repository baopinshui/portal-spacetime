from contextlib import ExitStack
import json
import os
from pathlib import Path
import subprocess as sp
import sys
from PIL import Image, ImageFilter

from prepare import w, prev, start, playhead, count, release, paper_start, ease
sys.path.insert(0,str(prev.parent/'chapter-seven-gravity-compare'))
import compose as old

video='第七节_低速上下门间俯视自由落体.mp4'
push='第七节_自由落体右推桌面黄蓝双线.mp4'
labels='第七节_自由落体相机参数随画面退出.mov'
inset='第七节_引力势对照双窗淡出.mov'
end=playhead+1
fade=28
edits=[[start,start+paper_start,video,'',0],[start+paper_start,end,push,'',0],
       [start,start+fade,inset,'',2],[start,end,labels,'',1]]
media=w.parents[1]/'剪辑/视频'
old.w=w


def shift(k):
    return round(1920*ease(k,paper_start,count-1))


def encode_scenes(only_paper=False):
    paper=Image.open(w/'paper.png').convert('RGB')
    with ExitStack() as stack:
        fly=None if only_paper else stack.enter_context(old.encoder(video,False,paper_start))
        slide=stack.enter_context(old.encoder(push,False,count-paper_start))
        for k in range(paper_start if only_paper else 0,count):
            with Image.open(w/'frames-frequency'/f'R{k:04}.jpg') as frame:
                img=frame.convert('RGB')
            blur=1-ease(k,8,46)
            if blur:
                img=Image.blend(img.filter(ImageFilter.GaussianBlur(19*blur)),Image.new('RGB',old.size),.27*blur)
            if k<paper_start:
                fly.write(img.tobytes())
            else:
                x=shift(k)
                merged=Image.new('RGB',old.size)
                merged.paste(img,(-x,0));merged.paste(paper,(1920-x,0))
                slide.write(merged.tobytes())


def encode_hud():
    gutter=old.hud(620).crop((0,0,1920,155))
    group=old.group([('光速：299792458 m/s',0),('相机四速：跟随实际位移',32),('频移：开',64),
                     ('光路：零测地线',96),('门对：R=2 m',136),('a=0.3 m  h=0.12 m',168)])
    full=Image.new('RGBA',old.size)
    full.alpha_composite(gutter);full.alpha_composite(group,(13,165));full.alpha_composite(old.resting,(13,373))
    with old.encoder(labels,True,count) as sink:
        for k in range(count):
            x=shift(k)
            cell=Image.new('RGBA',old.size)
            cell.alpha_composite(old.opacity(full,ease(k,45,61)),(-x,0))
            sink.write(cell.tobytes())


def encode_inset():
    # Continue the same two source streams, interpolation and masks from the previous shot.
    import inspect
    sys.path.insert(0,str(prev))
    import finish
    s=inspect.getsource(finish.build_inset)
    s=s.replace('n=end-focus','n=fade')
    s=s.replace('fade=t=in:s=8:n=24:alpha=1[out]',
               'trim=start_frame=605:end_frame=633,setpts=PTS-STARTPTS,fade=t=out:s=0:n=27:alpha=1[out]')
    s=s.replace("dest=w/'encoded-frequency'/foreground","dest=w/'encoded-frequency'/inset")
    ns=dict(globals())
    exec(s,ns);ns['build_inset']()


def install_files():
    for a,b,name,_,track in edits:
        source=w/'encoded-frequency'/name
        old.probe(source,b-a)
        target=media/name
        if not target.exists():os.link(source,target)
        assert os.path.samefile(source,target)
    (w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
    text=(prev.parent/'chapter-seven-gravity-compare/insert.jsx').read_text('utf-8-sig')
    text=text.replace('chapter-seven-gravity-compare',w.name).replace('第七节_无限下落_桌面叠化上下门.mp4','第七节_低速双门逆时针环绕与虚焦.mp4')
    # A newly started CC 2022 ExtendScript session has no built-in JSON module.
    text=text.replace('JSON.parse(file.read())', '('+json.dumps(edits,ensure_ascii=False)+')')
    (w/'insert.jsx').write_text(text,'utf-8-sig')


if __name__=='__main__':
    for name in sys.argv[1:]:
        {'scenes':encode_scenes,'paper':lambda:encode_scenes(True),'hud':encode_hud,'inset':encode_inset,'publish':install_files}[name]()
