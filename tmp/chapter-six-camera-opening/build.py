from pathlib import Path
import json
import os
import re
import shutil

w = Path(__file__).resolve().parent
old = w.parent / 'chapter-six-axis-flight'
cache = Path(os.environ['TEMP']) / 'portal-ch6-camera-opening'
cache.mkdir(exist_ok=True)
s = (old / 'shot.js').read_text('utf8')
assert s.count('at(eye,along,-size*y)') == 1
s = s.replace('function triangle(eye,heading){', '''function triangle(eye,heading){
   // The eye is the obtuse vertex. The view opens from it toward the opposite side.''')
(w / 'shot.js').write_text(s.replace('at(eye,along,-size*y)', 'at(eye,along,size*y)'), 'utf8')

r = (old / 'desk.cjs').read_text('utf8')
r = r.replace("dir=__dirname,prof=fs.mkdtempSync(path.join(dir,'cache','chrome-')),file=path.join(dir,'desk.html')",
              "dir=__dirname,cache=path.join(os.tmpdir(),'portal-ch6-camera-opening'),prof=fs.mkdtempSync(path.join(cache,'chrome-')),file=path.resolve(dir,'../chapter-six-axis-flight/desk.html')")
r = r.replace("path.join(dir,'math.json')", "path.resolve(dir,'../chapter-six-axis-flight/math.json')")
r = r.replace("path.join(dir,'cache',scout?", "path.join(cache,scout?")
r = r.replace('Array.from({length:534},(_,i)=>i)', 'Array.from({length:433},(_,i)=>i+101)')
(w / 'desk.cjs').write_text(r, 'utf8')

cuts = [(0,187,'第六节_轴线机位_A门前等待','第六节_A门前等待_视线朝向转轴'),
        (187,543,'第六节_轴线机位_由分屏展开','第六节_分屏展开_视线随门映射')]
(w / 'edits.json').write_text(json.dumps([[80532+a,80532+b,o+'.mp4',n+'.mp4'] for a,b,o,n in cuts],ensure_ascii=False), 'utf8')
for name in ['relink.jsx','proof.jsx']:
    s=(old/name).read_text('utf-8-sig').replace(old.name,w.name)
    if name=='proof.jsx':
        s=re.sub(r'var frames=\[.*?\]', 'var frames=[80682,80719,80806,80816,80832,80942,80994,81074]', s)
    (w/name).write_text(s,'utf-8-sig')
