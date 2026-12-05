from pathlib import Path
import os
import sys
import re
import json
import shutil
import cv2

w = Path(__file__).resolve().parent
previous = w.parent / 'chapter-six-question-glyph'
scene = w.parent / 'chapter-six-paper-question'
sys.path.insert(0, str(scene))
import film
from prepare import project, start, clause

cache = Path(os.environ['TEMP']) / 'portal-ch6-retreat-speed'
old = cache.parent / 'portal-ch6-question-glyph'
oldname = json.loads((previous/'edits.json').read_text('utf8'))[0][3]
name = '第六节_黄门追上后退的相机_后退速度.mp4'
checks = [0,43,69,93,134,193,220,238,250,257,280,290,420]

def prepare():
    (cache/'desk').mkdir(parents=True,exist_ok=True)
    (cache/'program').mkdir(exist_ok=True)
    for k in [*range(44), *range(257,clause-start)]:
        f = f'f{k:04}.jpg'
        if not (cache/'desk'/f).exists():
            os.link(old/'desk'/f, cache/'desk'/f)
    renderer = (previous/'desk.cjs').read_text('utf8').replace(old.name,cache.name)
    renderer = renderer.replace('length:556',f'length:{clause-start}')
    (w/'desk.cjs').write_text(renderer,'utf8')
    href = (previous/'relink.jsx').read_text('utf-8-sig').replace(previous.name,w.name)
    (w/'relink.jsx').write_text(href,'utf-8-sig')
    (w/'edits.json').write_text(json.dumps([[start,clause,oldname,name]],ensure_ascii=False),'utf8')
    proof = (previous/'proof.jsx').read_text('utf-8-sig').replace(old.name,cache.name)
    proof = re.sub(r'var frames=\[.*?\]', 'var frames='+json.dumps([start+k for k in checks]), proof)
    (w/'proof.jsx').write_text(proof,'utf-8-sig')

def encode():
    stage = cache/name
    target = project/'视频'/name
    assert not target.exists()
    film.cache = cache
    film.encode(0,clause-start,stage)
    video = cv2.VideoCapture(str(stage))
    assert [video.get(k) for k in (7,3,4,5)] == [clause-start,1920,1080,60]
    video.release()
    shutil.copyfile(stage,target)

if __name__=='__main__':
    (encode if '--encode' in sys.argv else prepare)()
