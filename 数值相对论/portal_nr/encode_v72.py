"""CPU encoder and end-to-end video check for the two full_15 films.

Use the system Python with NumPy and Pillow. Run once per film, e.g.
    python encode_v72.py space
    python encode_v72.py null
Add --layout for an offline label check, --preview 359 for one real frame,
or --verify to check an already published film while the RGB sources exist.
"""
import argparse
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE=Path(__file__).resolve().parents[1]
ROOT=Path('E:/portal_v72_render/frames_ab')
OUT=BASE/'视频输出'/'v7.2_留档'
LOG=BASE/'portal_nr'/'logs'/'full_15'/'film'
W,H,FPS,N=1116,1080,60,360
SEQ=[0]*18+list(range(N))+[N-1]*54
END=1.3648268799320982
WARN_AT=1.35420
WARNING='抽样约束残差已超过源项'
NAMES={'space':'纯类空测地线','null':'零测地线'}
LABELS={'space':'等时切片','null':'近机位 · 频移开'}
AA=3
FONT=Path(os.environ['WINDIR'])/'Fonts'


def tools():
    packages=Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages'
    for ff in packages.glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'):
        if ff.with_name('ffprobe.exe').is_file():
            return ff,ff.with_name('ffprobe.exe')
    ff,probe=shutil.which('ffmpeg'),shutil.which('ffprobe')
    if not ff or not probe:raise FileNotFoundError('ffmpeg and ffprobe are required')
    return ff,probe


@lru_cache(None)
def font(face,size):
    return ImageFont.truetype(str(FONT/face),size*AA)


def annotate(film,t):
    w,h=356,138
    layer=Image.new('RGBA',(w*AA,h*AA))
    draw=ImageDraw.Draw(layer)
    bottom=0
    def line(y,text,face,size,color):
        nonlocal bottom
        xy=(4*AA,y*AA)
        style=dict(font=font(face,size),anchor='lt',stroke_width=4)
        a,b,c,d=draw.textbbox(xy,text,**style)
        if a<0 or b<bottom or c>w*AA or d>h*AA:
            raise ValueError(f'clipped or overlapping label {text}')
        draw.text(xy,text,fill=color,stroke_fill=(26,38,57,220),**style)
        bottom=d
    line(4,'v7.2   '+NAMES[film]+'  ·  '+LABELS[film],'msyhbd.ttc',23 if film=='space' else 21,'white')
    line(41,f't = {t:.6f}   c = 1','consolab.ttf',23,'white')
    if film=='null':
        line(75,'t = 0 的入射光取自静态场景','msyh.ttc',18,(241,246,251,255))
    if t>=WARN_AT:
        line(106 if film=='null' else 75,WARNING,'msyhbd.ttc',18,(255,204,147,255))
    return layer.resize((w,h),Image.Resampling.LANCZOS)


def layout(film):
    # Synthetic backgrounds only. Never probe the raw frame drive here.
    image=Image.new('RGB',(832,188))
    for j,(t,color) in enumerate(((WARN_AT-1.e-6,'#687e98'),(END,'#859cae'))):
        x=416*j
        image.paste(color,(x,0,x+416,188))
        layer=annotate(film,t)
        image.paste(layer,(x+25,25),layer)
    image.save(LOG/f'layout_{film}.png')


def path(film,i):
    stem='shift' if film=='null' else 'space'
    return ROOT/f'{stem}_{i:04d}.rgbz'


def timeline(film):
    rows=[]
    for i in range(N):
        file=path(film,i)
        r=json.loads(file.with_suffix('.json').read_bytes())
        status=r['status']
        if r.get('palette')!='cool-A_warm-B' or not r['camera_g00']<0:
            raise ValueError(f'inconsistent palette or camera at {file}')
        if (r['index']!=i or len(status)<2 or any(type(v) is not int or v<0 for v in status)
                or sum(status[:2])!=W*H or any(status[2:]) or not file.is_file()):
            raise ValueError(f'invalid or incomplete frame {file}')
        if (not math.isfinite(r['t']) or not math.isfinite(r['tau']) or
                abs(r['t']-r['tau']*(.6/math.pi))>1.e-10):
            raise ValueError(f'bad clock at {file}')
        if film=='null':
            d=r['D_percentiles']
            if len(d)!=5 or not np.isfinite(d).all() or min(d)<=0 or d!=sorted(d):
                raise ValueError(f'invalid spectrum {file}')
        rows.append(r)
    if (rows[0]['t']!=0. or abs(rows[-1]['t']-END)>1.e-10 or
            not np.all(np.diff([r['t'] for r in rows])>0)):
        raise ValueError('wrong full_15 frame schedule')
    return rows


def render(film,row):
    file=path(film,row['index'])
    raw=zlib.decompress(file.read_bytes())
    if len(raw)!=W*H*3 or zlib.crc32(raw)!=row['crc32']:
        raise ValueError(f'bad RGB size or checksum {file}')
    image=Image.frombytes('RGB',(W,H),raw)
    layer=annotate(film,row['t'])
    image.paste(layer,(25,25),layer)
    return image


def sample(data,j):
    return np.frombuffer(data,np.uint8).reshape(H,W,3)[j%5::5,j%7::7]


def sources(film,rows,pipe=None):
    # Capture reference pixels during the first pass. The full decode can
    # verify all frames without a second pass over the mechanical drive.
    refs=[]
    prev=None
    for j,i in enumerate(SEQ):
        if i!=prev:
            data=render(film,rows[i]).tobytes()
            prev=i
            if i%60==59:print(f'{film} sources {i+1}/{N}',flush=True)
        if pipe is not None:pipe.write(data)
        refs.append(sample(data,j).copy())
    return refs


def verify(film,file,ff,probe,refs,warning):
    fields='codec_name,width,height,nb_frames,duration,avg_frame_rate,pix_fmt,color_space,color_transfer,color_primaries'
    streams=json.loads(subprocess.check_output([probe,'-v','error','-show_entries',
                           f'stream={fields}','-of','json',file]))['streams']
    expected=dict(codec_name='h264',width=W,height=H,pix_fmt='yuv420p',color_space='bt709',
                  color_transfer='bt709',color_primaries='bt709',avg_frame_rate=f'{FPS}/1')
    if (len(streams)!=1 or any(streams[0].get(k)!=v for k,v in expected.items())
            or int(streams[0]['nb_frames'])!=len(SEQ)
            or abs(float(streams[0]['duration'])-len(SEQ)/FPS)>.0001):
        raise ValueError(f'unexpected video stream {streams}')
    errors=[]
    with subprocess.Popen([ff,'-xerror','-v','error','-threads','4','-i',file,
            '-filter_threads','2','-f','rawvideo','-pix_fmt','rgb24','-'],
            stdout=subprocess.PIPE) as decoder:
        for j,ref in enumerate(refs):
            data=decoder.stdout.read(W*H*3)
            if len(data)!=W*H*3:raise RuntimeError(f'truncated at {j}')
            diff=sample(data,j).astype(np.float32)-ref
            errors.append((np.abs(diff).mean(),np.square(diff).mean()))
            if j in (0,168,298,warning-1,warning,377,431):
                Image.frombytes('RGB',(W,H),data).save(LOG/f'{film}_qa_{j:03d}.png')
        if decoder.stdout.read(1) or decoder.wait():raise RuntimeError('decode failed')
    e=np.asarray(errors)
    if len(e)!=len(SEQ) or not np.isfinite(e).all() or e[:,0].max()>8:
        raise ValueError('frame count or RGB mismatch')
    digest=hashlib.sha256()
    with file.open('rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):digest.update(block)
    mse=float(e[:,1].mean())
    return dict(stream=streams[0],decoded=len(e),mean_rgb_mae=float(e[:,0].mean()),
                worst_frame_rgb_mae=float(e[:,0].max()),rgb_psnr=10*math.log10(255**2/mse) if mse else None,
                sha256=digest.hexdigest(),bytes=file.stat().st_size)


def encode(film,verify_only=False):
    ff,probe=tools()
    suffix='_频移' if film=='null' else ''
    target=OUT/f'传送门_v7.2_{NAMES[film]}{suffix}.mp4'
    if not verify_only and target.exists():raise FileExistsError(target)
    rows=timeline(film)
    warning=next(j for j,i in enumerate(SEQ) if rows[i]['t']>=WARN_AT)
    if verify_only:
        source=target
        refs=sources(film,rows)
    else:
        OUT.mkdir(parents=True,exist_ok=True)
        source=target.with_suffix(f'.{os.getpid()}.part.mp4')
        cmd=[ff,'-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-framerate',str(FPS),'-i','-','-an','-filter_threads','2',
             '-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+lanczos,format=yuv420p,'
                   'setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
             '-c:v','libx264','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709',
             '-preset','fast','-crf','12','-g','60','-threads','5',
             '-movflags','+faststart',source]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
            refs=sources(film,rows,encoder.stdin)
            encoder.stdin.close()
            if encoder.wait():raise RuntimeError('encoding failed')
    report=verify(film,source,ff,probe,refs,warning)
    print(film,report,flush=True)
    report.update(name=target.name,frames=rows,sequence=SEQ,warning=WARNING,warning_t= WARN_AT,
                  warning_first_frame=warning,warning_source_index=SEQ[warning])
    record=LOG/f'video_{film}.json'
    staged=record.with_suffix('.part.json')
    staged.write_text(json.dumps(report,ensure_ascii=False,indent=1,allow_nan=False),encoding='utf8')
    if not verify_only:source.rename(target)
    staged.replace(record)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('film',choices=list(NAMES))
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--layout',action='store_true')
    mode.add_argument('--preview',type=int)
    mode.add_argument('--verify',action='store_true')
    args=p.parse_args()
    LOG.mkdir(parents=True,exist_ok=True)
    if args.layout:layout(args.film)
    elif args.preview is not None:
        i=args.preview
        if not 0<=i<N:p.error('preview index out of range')
        row=json.loads(path(args.film,i).with_suffix('.json').read_bytes())
        if row['index']!=i:raise ValueError('wrong preview index')
        render(args.film,row).save(LOG/f'{args.film}_preview_{i:04d}.png')
    else:encode(args.film,args.verify)
