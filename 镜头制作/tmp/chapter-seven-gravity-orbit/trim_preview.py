import json
import subprocess as sp
import numpy as np

from verify import reduced, alpha, old, w, media, start, focus, end, origin, join, background, foreground


def trim():
    # The legacy H.264 exporter can round the end of a fractional second down.
    # Match moving frames from both sides of the cut before removing handles.
    source=w/'with-handles.mp4'
    info=json.loads(sp.check_output([old.ff.with_name('ffprobe.exe'),'-v','error','-select_streams','v:0',
                                     '-show_entries','stream=nb_frames','-of','json',source]))
    frames=int(info['streams'][0]['nb_frames'])
    preview_start=start-60
    n=end-preview_start
    scores=[]
    for a in [start+92,start+244,focus+126,focus+327,focus+542]:
        ref=old.read_one(media/background,a-start).convert('RGBA')
        if a<join:ref.alpha_composite(alpha(media/old.names[1],a-origin))
        if a>=focus:ref.alpha_composite(alpha(media/foreground,a-focus))
        wanted=reduced(ref)
        row=[]
        for offset in range(5):
            img=old.read_one(source,a-preview_start+offset)
            row.append(np.abs(wanted-reduced(img)).mean())
        scores.append(row)
    score=np.array(scores).mean(axis=0)
    first=int(np.argmin(score))
    print('source frames',frames,'scores by offset',score.round(3),'first',first,flush=True)
    assert frames>=first+n and first in [1,2,3]
    sp.run([old.ff,'-v','error','-y','-i',source,'-vf',f'trim=start_frame={first}:end_frame={first+n},setpts=PTS-STARTPTS',
            '-an','-c:v','libx264','-crf','13','-preset','fast','-threads','5','-pix_fmt','yuv420p',
            '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',w/'review.mp4'],check=True)


if __name__=='__main__':
    trim()
