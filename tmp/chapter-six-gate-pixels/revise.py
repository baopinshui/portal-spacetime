import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg

w = Path(__file__).resolve().parent
tmp = w.parent
paper = tmp / 'chapter-six-paper-question'
uniform = tmp / 'chapter-six-uniform-return'
cache = Path(os.environ['TEMP']) / 'portal-ch6-gate-pixels'
old = cache.parent / 'portal-ch6-blue-mosaic'
current = cache.parent / 'portal-ch6-uniform-return'
movie = tmp.parent / '剪辑/视频'
start = 83367
checks = [166, 213, 225, 233, 242, 249, 250, 251, 257, 264, 273, 286, 290, 291, 300, 315, 420, 555, 556, 570, 585, 607, 631, 689]
cuts = [
    (83367, 83658, '第六节_后退相机与蓝门渐粗马赛克', '第六节_后退相机与蓝门逐格打码'),
    (83658, 83923, '第六节_蓝门粗像素与问号', '第六节_蓝门逐格打码与问号'),
    (83923, 84057, '第六节_俯视纸面转为旋转嵌入孔_匀速时间', '第六节_蓝门逐格打码接旋转嵌入孔')
]

def setup():
    for d in ['desk','program','bridge/desk']:
        (cache/d).mkdir(parents=True, exist_ok=True)
    prior = (tmp/'chapter-six-paper-offaxis/shot.js').read_text('utf8')
    section = (paper/'continuation.js').read_text('utf8')
    (paper/'shot.js').write_text(prior[:prior.index('  const visA=')] + section + '\n' +
                                 prior[prior.index('async function setupDesk'):], 'utf8')
    for i in range(184):
        f = f'f{i:04}.jpg'
        if not (cache/'desk'/f).exists():
            os.link(old/'desk'/f, cache/'desk'/f)
    runner = (tmp/'chapter-six-blue-mosaic/desk.cjs').read_text('utf8')
    (w/'desk.cjs').write_text(runner.replace(old.name,cache.name),'utf8')
    r = (uniform/'relink.jsx').read_text('utf-8-sig')
    (w/'relink.jsx').write_text(r.replace(uniform.name,w.name),'utf-8-sig')
    rows = [[a,b,before+'.mp4',after+'.mp4'] for a,b,before,after in cuts]
    (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    proof = (uniform/'proof.jsx').read_text('utf-8-sig').replace(current.name, cache.name)
    proof = re.sub(r'var frames=\[.*?\]', 'var frames='+str([start+k for k in checks]), proof)
    (w/'proof.jsx').write_text(proof,'utf-8-sig')

def media():
    # Feed the new flat paper into the current uniform-speed transition.
    spec = importlib.util.spec_from_file_location('uniform_return',uniform/'revise.py')
    bridge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bridge)
    bridge.flat = cache/'desk'
    out = cache/'bridge/desk'
    for k in range(134):
        name = f'f{k:04}.jpg'
        dst = out/name
        if dst.exists():
            continue
        if k >= 52:
            os.link(current/'composite'/name, dst)
        else:
            bridge.compose(k).save(dst, quality=98, subsampling=0)
    spec = importlib.util.spec_from_file_location('paper_film',paper/'film.py')
    film = importlib.util.module_from_spec(spec)
    sys.path.insert(0,str(paper))
    spec.loader.exec_module(film)
    for i,(a,b,_,name) in enumerate(cuts):
        film.cache = cache if i < 2 else cache/'bridge'
        fname = name+'.mp4'
        target = movie/fname
        assert not target.exists(), target
        film.encode(a-start if i < 2 else 0, b-a, cache/fname)
        stream = cv2.VideoCapture(str(cache/fname))
        assert [stream.get(j) for j in (7,3,4,5)] == [b-a,1920,1080,60]
        stream.release()
        shutil.copyfile(cache/fname,target)

def preview():
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-y','-framerate','60',
        '-start_number','175','-i',str(cache/'desk/f%04d.jpg'),'-frames:v','210',
        '-vf','crop=640:800:660:158,scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
        '-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-colorspace','bt709','-movflags','+faststart',
        str(w/'蓝门打码预览.mp4')],check=True)

if __name__ == '__main__':
    {'setup':setup,'media':media,'preview':preview}[sys.argv[1]]()
