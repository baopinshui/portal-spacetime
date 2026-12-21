from pathlib import Path
import subprocess,shutil
from PIL import Image,ImageFilter
d=Path(__file__).parent
media=Path('剪辑/视频')
desk_path=media/'第四节_AB效应_绿板桌面螺线管.png'
shutil.copyfile(d/'desk.png',desk_path)
desk=Image.open(desk_path).convert('RGB')
source=Image.open(media/'第四节_B门经过_横向俯视定格_弱反光.png').convert('RGBA')
source.alpha_composite(Image.open('tmp/holonomy-definition/marks.png').convert('RGBA'))
source=source.convert('RGB')
shade=Image.new('RGB',desk.size,(11,17,24))
def smooth(k,start,end):
    t=max(0,min(1,(k-start)/(end-start)))
    return t*t*t*(10+t*(-15+6*t))
def soften(im,r,opacity):return Image.blend(im.filter(ImageFilter.GaussianBlur(r)),shade,opacity)
dark_scene=soften(source,28,.70)
dark_desk=soften(desk,22,.65)
ff='D:/Flowframes/FlowframesData/pkgs/av/ffmpeg.exe'
args=[ff,'-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','60','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','6','-crf','14','-preset','veryfast','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(media/'第四节_和乐定义_叠化到螺线管桌面.mp4')]
with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
    for k in range(504):
        if k<=36:
            u=k/36
            t=u*u*(3-2*u)
            im=soften(source,28*t,.70*t)
        elif k<72:im=dark_scene
        elif k<=370:im=Image.blend(dark_scene,dark_desk,smooth(k,72,370))
        else:
            u=smooth(k,392,503)
            im=soften(desk,22*(1-u),.65*(1-u)) if u else dark_desk
        proc.stdin.write(im.tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('背景编码失败')
