from pathlib import Path
import json
import subprocess
import sys

import numpy as np
from PIL import Image

from compose import count, end, ff, media, names, probe, read_one, root, size, start, w


def timestamp(frame):
    millis = round(frame * 1000 / 60)
    seconds, millis = divmod(millis, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02},{millis:03}'


def rgba(path, frame):
    data = subprocess.check_output([ff, '-v', 'error', '-ss', str(frame / 60), '-i', path,
                                    '-frames:v', '1', '-pix_fmt', 'rgba', '-f', 'rawvideo', '-'])
    return Image.frombytes('RGBA', size, data)


def reduced(image):
    return np.asarray(image.convert('RGB').resize((480,270), Image.Resampling.BOX), dtype=float)


def build():
    sys.path.insert(0, str(w.parent / 'chapter-six-intuition'))
    from captions import captions
    edits = [(max(a,start)-start,min(b,end)-start,line)
             for a,b,line in captions(root / '剪辑/传送门.prproj') if a < end and b > start]
    srt = w / '备用镜头.srt'
    srt.write_text('\n\n'.join(f'{i}\n{timestamp(a)} --> {timestamp(b)}\n{line}'
                              for i,(a,b,line) in enumerate(edits,1)) + '\n', encoding='utf-8')
    dest = root / '视频输出/备用镜头' / names[0]
    dest.parent.mkdir(parents=True,exist_ok=True)
    provisional = w / '备用合成.mp4'
    native, hud = [w / 'encoded-frequency' / n for n in names[:2]]
    inset = media / names[2]
    # All three source layers are progressive 60 fps. Let the short inset end naturally.
    subprocess.run([ff, '-y','-v','error','-i',native,'-i',hud,'-i',inset,'-i',srt,
                    '-filter_complex_threads','3','-filter_complex',
                    '[0:v][1:v]overlay=eof_action=pass[scene];[scene][2:v]overlay=eof_action=pass[out]',
                    '-map','[out]','-map','3:s:0','-c:s','mov_text','-metadata:s:s:0','language=zho',
                    '-disposition:s:0','0','-c:v','libx264','-crf','15','-preset','fast','-threads','6',
                    '-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709',
                    '-color_trc','bt709','-movflags','+faststart',provisional],check=True)
    probe(provisional,count)
    info=json.loads(subprocess.check_output([ff.with_name('ffprobe.exe'),'-v','error','-show_streams',
                                            '-of','json',provisional]))
    assert [s['codec_type'] for s in info['streams']]==['video','subtitle']
    errors=[]
    for k in [0,43,84,150,203,304,464,555,620]:
        wanted=read_one(native,k).convert('RGBA')
        wanted.alpha_composite(rgba(hud,k))
        if k<46:
            wanted.alpha_composite(rgba(inset,k))
        error=np.abs(reduced(wanted)-reduced(read_one(provisional,k))).mean()
        assert error < 4,(k,error)
        errors.append(round(float(error),2))
    provisional.replace(dest)
    print(dest, '621 frames at 60 fps;', 'sampled mean channel errors', errors)


if __name__=='__main__':
    build()
