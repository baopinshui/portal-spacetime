"""Render the three SI rim encounters using the official v3.3 atlas shaders."""
from pathlib import Path
import json,os,subprocess,tempfile
from PIL import Image,ImageDraw,ImageFont

here=Path(__file__).resolve().parent
root=here.parent
batch=Path('E:/传送门计算结果/凝胶三方向-20261117-190405/v3.3光线追踪场景')
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
output=root/'视频输出/凝胶撞击门沿_三个方向_45秒.mp4'
def encode(*args):
    subprocess.run([str(ff),'-v','error','-y',*map(str,args)],check=True)

def make_label(folder,mode,top,scale):
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    lines=[f"SI 凝胶 · {mode} · "+("俯视" if top else "随行四视角"),
           "R = 2 m   a = 0.09 m   h = 2a/π",
           "L0 = 0.88 m   v0 = 3 m/s   ρ = 1030 kg/m³",
           "μ = 10 kPa   μv = 5 kPa   τ = 0.1 s",
           f"von Mises = 0–{scale/1000:.1f} kPa   FOV 110°   0.2×"]
    image=Image.new('RGBA',(int(max(font.getlength(line) for line in lines))+8,30*len(lines)+6))
    pen=ImageDraw.Draw(image)
    for row,line in enumerate(lines):
        pen.text((3,2+30*row),line,font=font,fill=(242,245,247,255),stroke_width=1,stroke_fill=(20,26,31,204))
    p=folder/(mode+str(top)+'.png');image.save(p);return p

with tempfile.TemporaryDirectory(prefix='rim-film-',dir=root/'tmp') as tmp:
    work=Path(tmp);parts=[]
    for mode in ('门外径向','门内径向','法向入射'):
        folder=batch/mode;meta=json.loads((folder/'result.material.json').read_text(encoding='utf8'));shots=[]
        for view in range(5):
            target=work/f'{mode}-{view}.mp4';shots.append(target)
            env=dict(os.environ,RIM_BENCH_W=str(1920 if view==0 else 960),RIM_BENCH_H=str(1080 if view==0 else 540),
                     PORTAL_MOVIE_SHOT=json.dumps(dict(mode=mode,folder=str(folder),view=view,ffmpeg=str(ff),out=str(target)),ensure_ascii=False))
            print(mode,view,flush=True)
            subprocess.run(['deno','run','-A',str(here/'benchmark_playback.mjs'),str(here)],cwd=root,env=env,check=True)
        for top in [True,False]:
            files=shots[:1] if top else shots[1:];label=make_label(work,mode,top,meta['maxStress'])
            inputs=[a for p in [*files,label] for a in ('-i',p)]
            filt='[0:v][1:v]overlay=24:24' if top else '[0:v][1:v][2:v][3:v]xstack=inputs=4:layout=0_0|w0_0|0_h0|w0_h0[g];[g][4:v]overlay=24:24'
            segment=work/f'{mode}-{top}-final.mp4'
            encode(*inputs,'-filter_complex',filt+'[out]','-map','[out]','-an','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-frames:v',300 if top else 600,segment)
            parts.append(segment)
    listing=work/'concat.txt';listing.write_text(''.join("file '"+p.as_posix()+"'\n" for p in parts),encoding='utf8')
    final=work/'movie.mp4'
    encode('-f','concat','-safe','0','-i',listing,'-c','copy','-movflags','+faststart',final)
    final.replace(output)
    print(output,flush=True)
