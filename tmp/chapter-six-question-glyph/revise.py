import json
import os
import re
import shutil
import sys
from pathlib import Path

w = Path(__file__).resolve().parent
previous = w.parent / 'chapter-six-paper-question'
sys.path.insert(0, str(previous))
from prepare import cache as old_cache, cuts, project, start
from film import encode

cache = Path(os.environ['TEMP']) / 'portal-ch6-question-glyph'
cache.mkdir(exist_ok=True)
names = ['第六节_黄门追上后退的相机_白字问号.mp4', '第六节_蓝门出口的问号_白字描边.mp4']
checks = [0, 257, 265, 280, 290, 291, 304, 316, 420, 555]

def prepare():
    (cache / 'program').mkdir(exist_ok=True)
    (cache / 'desk').mkdir(exist_ok=True)
    for k in range(266):
        name = f'f{k:04}.jpg'
        target = cache / 'desk' / name
        if not target.exists():
            os.link(old_cache / 'desk' / name, target)
    original = (previous / 'desk.cjs').read_text('utf8')
    (w / 'desk.cjs').write_text(original.replace(old_cache.name, cache.name).replace("path.join(dir,'shot.js')", "path.resolve(dir,'../chapter-six-paper-question/shot.js')"), 'utf8')
    relink = (w.parent / 'chapter-six-paper-offaxis/relink.jsx').read_text('utf-8-sig').replace('chapter-six-paper-offaxis', w.name)
    (w / 'relink.jsx').write_text(relink, 'utf-8-sig')
    edits = [[a,b,n,new] for (a,b,n),new in zip(cuts,names)]
    (w / 'edits.json').write_text(json.dumps(edits,ensure_ascii=False), 'utf8')
    proof = (previous / 'proof.jsx').read_text('utf-8-sig').replace(old_cache.name,cache.name)
    proof = re.sub(r'var frames=\[.*?\]', 'var frames='+json.dumps([37240]+[start+k for k in checks]), proof)
    (w / 'proof.jsx').write_text(proof, 'utf-8-sig')

def media():
    import cv2
    import film
    film.cache = cache
    for (a,b,_),new in zip(cuts,names):
        target = project / '视频' / new
        assert not target.exists()
        stage = cache / new
        encode(a-start, b-a, stage)
        stream = cv2.VideoCapture(str(stage))
        assert [stream.get(i) for i in (7,3,4,5)] == [b-a,1920,1080,60]
        stream.release()
        shutil.copyfile(stage, target)

if __name__ == '__main__':
    (media if '--encode' in sys.argv else prepare)()
