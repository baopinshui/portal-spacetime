"""Encode both v5 replays at 60 fps, check all frames of the final H.264 files."""
from pathlib import Path
from functools import lru_cache
import argparse, json, os, subprocess, zlib, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE/'tmp'/'v5_archive_frames'
OUT = BASE/'视频输出'/'v5_留档'
LOG = BASE/'portal_nr'/'logs'/'full_04'
FF = next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/bin/ffmpeg.exe'))
PROBE = FF.with_name('ffprobe.exe')
W, H = 1116, 1080
FPS = 60
N = 360
SEQ = [0]*18 + list(range(N)) + [N-1]*54
NAMES = dict(space='纯类空测地线', null='零测地线')
LABELS = dict(space='等时切片', null='近机位 · 频移开')
AA = 3
FONT = Path(os.environ['WINDIR'])/'Fonts'

@lru_cache(None)
def font(name, size):
    return ImageFont.truetype(str(FONT/name), size*AA)

def annotate(film, seconds):
    layer=Image.new('RGBA',(326*AA,112*AA))
    canvas=ImageDraw.Draw(layer)
    def line(y, s, face, size, color):
        typ=font(face,size)
        canvas.text((4*AA,y*AA),s,font=typ,anchor='lt',fill=color,stroke_width=4,
                        stroke_fill=(26,38,57,200))
        if canvas.textlength(s,font=typ)>320*AA:raise ValueError(s)
    line(4,'v5   '+NAMES[film]+'  ·  '+LABELS[film],'msyhbd.ttc',23 if film=='space' else 21,'white')
    line(41,f't = {seconds:.6f}   c = 1','consolab.ttf',23,'white')
    if film=='null':
        line(75,'t = 0 的入射光取自静态场景','msyh.ttc',18,(241,246,251,255))
    return layer.resize((326,112),Image.Resampling.LANCZOS)

@lru_cache(2)
def render(film, i):
    stem='shift' if film=='null' else 'space'
    file=ROOT/f'{stem}_{i:04d}.rgbz'
    r=json.loads(file.with_suffix('.json').read_text())
    raw=zlib.decompress(file.read_bytes())
    if film=='null':
        d=r['D_percentiles']
        if not np.isfinite(d).all() or min(d)<=0 or len(d)!=5 or d!=sorted(d):raise ValueError('bad spectrum')
    if (r['index']!=i or sum(r['status'][:2])!=W*H or any(r['status'][2:]) or
        len(raw)!=W*H*3 or zlib.crc32(raw)!=r['crc32']):
        raise ValueError(f'frame failed {file}')
    im=Image.frombytes('RGB',(W,H),raw)
    text=annotate(film,r['t'])
    im.paste(text,(25,25),text)
    return im.tobytes(),r

def encode(film):
    OUT.mkdir(exist_ok=True)
    suffix='_频移' if film=='null' else ''
    target=OUT/f'传送门_v5_{NAMES[film]}{suffix}.mp4'
    tmp=target.with_suffix('.part.mp4')
    if target.exists():raise FileExistsError(target)
    command=[FF,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
             '-framerate',str(FPS),'-i','-','-an','-filter_threads','2',
             '-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+lanczos,format=yuv420p',
             '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
             '-c:v','libx264','-preset','fast','-crf','12','-g','60','-threads','5',
             '-movflags','+faststart',tmp]
    frames={}
    with subprocess.Popen(command,stdin=subprocess.PIPE) as ff:
        for i in SEQ:
            data,r=render(film,i)
            new=i not in frames
            frames[i]=r
            ff.stdin.write(data)
            if new and i%60==59:print('encoded',i+1,flush=True)
        ff.stdin.close()
        if ff.wait():raise RuntimeError('encoding failed')
    rows=list(frames.values())
    if (len(rows)!=N or rows[0]['t']!=0 or abs(rows[-1]['t']-.3768929960161006)>1.e-10 or
        not np.all(np.diff([r['t'] for r in rows])>0)):raise ValueError('timeline')
    check=verify(film,tmp)
    check.update(name=target.name,frames=rows,sequence=SEQ)
    tmp.rename(target)
    (LOG/f'video_{film}.json').write_text(json.dumps(check,ensure_ascii=False,indent=1),encoding='utf8')

def verify(film,file):
    fields='codec_name,width,height,nb_frames,duration,avg_frame_rate,pix_fmt,color_space'
    probe=json.loads(subprocess.check_output([PROBE,'-v','error','-show_entries',f'stream={fields}',
                                              '-of','json',file]))['streams']
    print(probe,flush=True)
    meta=probe[0]
    if (len(probe)!=1 or meta['width']!=W or meta['height']!=H or meta['avg_frame_rate']!=f'{FPS}/1'
        or int(meta['nb_frames'])!=len(SEQ) or abs(float(meta['duration'])-len(SEQ)/FPS)>.0001
        or meta['color_space']!='bt709'):raise ValueError('bad stream')
    # Decode the full film. Check image content against the matching annotated
    # source on a rotating subsample including the timestamp.
    errors=[]
    with subprocess.Popen([FF,'-xerror','-v','error','-threads','4','-i',file,'-filter_threads','2',
                           '-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE) as ff:
        for j,i in enumerate(SEQ):
            data=ff.stdout.read(W*H*3)
            def sample(b):
                return np.frombuffer(b,dtype=np.uint8).reshape(H,W,3)[j%5::5,j%7::7].astype(np.float32)
            if len(data)!=W*H*3:raise RuntimeError('truncated')
            ref=render(film,i)[0]
            diff=sample(data)-sample(ref)
            errors.append((np.abs(diff).mean(),np.square(diff).mean()))
            if j in (0,168,298,354,377,431):
                im=Image.frombytes('RGB',(W,H),data)
                im.save(ROOT/f'{film}_qa_{j}.png')
        if ff.stdout.read(1) or ff.wait():raise RuntimeError('decode failure')
    e=np.array(errors)
    res=dict(stream=meta,decoded=len(e),mean_rgb_mae=float(np.mean(e[:,0])),
             worst_frame_rgb_mae=float(np.max(e[:,0])),rgb_psnr=float(10*np.log10(255**2/e[:,1].mean())),
             sha256=hashlib.sha256(file.read_bytes()).hexdigest(),bytes=file.stat().st_size)
    print(res,flush=True)
    if not np.isfinite(e).all() or res['worst_frame_rgb_mae']>8:raise ValueError('excessive RGB errors')
    return res

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('film',choices=list(NAMES))
    p.add_argument('--preview',type=int)
    args=p.parse_args()
    if args.preview is None:encode(args.film)
    else:Image.frombytes('RGB',(W,H),render(args.film,args.preview)[0]).save(ROOT/f'{args.film}_preview.png')
