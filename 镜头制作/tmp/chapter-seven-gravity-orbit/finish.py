from contextlib import contextmanager
from pathlib import Path
import os
import subprocess as sp
import sys
from PIL import Image, ImageFilter

from orbit import original, w, root, origin, start, join, focus, end

sys.path.insert(0,str(original))
import compose as old

media=root/'剪辑/视频'
background='第七节_低速双门逆时针环绕与虚焦.mp4'
parameters='第七节_静止双门参数与重力箭头.mov'
foreground='第七节_无限下落与单值引力势_原片双窗.mov'


@contextmanager
def encoder(name,alpha,n):
    # Reuse the original segment's codecs, ranges and 60 Hz cadence.
    dest=old.w
    old.w=w
    try:
        with old.encoder(name,alpha,n) as sink:
            yield sink
    finally:
        old.w=dest


def build_background():
    with encoder(background,False,end-start) as sink:
        for a in range(start,end):
            k=a-origin
            cut=old.seam(k)
            with Image.open(w/'frames-frequency'/f'R{a-start:04}.jpg') as source:
                out=source.convert('RGB')
            if cut:
                with Image.open(original/'frames-frequency'/f'L{k:04}.jpg') as shown:
                    left=shown.convert('RGB')
                cx=(1920-cut)//2 if k<=374 else 480+(960-cut)
                right=cut//2
                mixed=Image.new('RGB',old.size)
                mixed.paste(left.crop((cx,0,cx+cut,1080)),(0,0))
                mixed.paste(out.crop((right,0,right+1920-cut,1080)),(cut,0))
                out=mixed
            u=old.smooth(a,focus,focus+32)
            if u:
                out=Image.blend(out.filter(ImageFilter.GaussianBlur(19*u)),Image.new('RGB',old.size),.27*u)
            sink.write(out.tobytes())


def build_params():
    image=old.hud(join-1-origin)
    with encoder(parameters,True,focus-join) as sink:
        for a in range(join,focus):
            fade=1-old.smooth(a,focus-14,focus-1)
            sink.write(old.opacity(image,fade).tobytes())


def build_inset():
    # An identical linear retime gives both experiments the same playback scale.
    # Two adjacent source frames suffice for interpolation at this rate.
    src=w.parent/'chapter-seven-gravity-intro/original-first-minute.mp4'
    n=end-focus
    tile=('crop=848:956:536:62,scale=768:866:flags=lanczos,setsar=1,'
          'settb=1/60000,setpts=PTS*5/4,framerate=fps=60:interp_start=0:interp_end=255:flags=0')
    filters=(f'[0:v]{tile}[l];[1:v]{tile}[r];'
             '[l]pad=772:866:0:0:white[ld];[ld][r]hstack=2,format=rgb24,'
             'pad=1546:872:3:3:white,format=rgba,pad=1920:1080:187:104:color=black@0,'
             'fade=t=in:s=8:n=24:alpha=1[out]')
    dest=w/'encoded-frequency'/foreground
    dest.parent.mkdir(exist_ok=True)
    sp.run([old.ff,'-v','error','-y','-ss','17.0','-i',src,'-ss','35.2','-i',src,
            '-filter_complex_threads','4','-filter_complex',filters,'-map','[out]','-an',
            '-frames:v',str(n),'-r','60','-c:v','qtrle','-pix_fmt','argb','-g','120',
            '-threads','4','-movflags','+faststart',dest],check=True)
    old.probe(dest,n)


def publish():
    spans={background:end-start,parameters:focus-join,foreground:end-focus}
    for name,span in spans.items():
        path=w/'encoded-frequency'/name
        old.probe(path,span)
        out=media/name
        if not out.exists():
            os.link(path,out)
        if not os.path.samefile(path,out):
            raise FileExistsError(out)


if __name__=='__main__':
    modes={'inset':build_inset,'background':build_background,'parameters':build_params,'publish':publish}
    for mode in sys.argv[1:]:
        modes[mode]()
