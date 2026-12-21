from pathlib import Path
import json
w=Path(__file__).resolve().parent
old='第七节_凝胶法向断面应力与章节标题.mp4';new='第七节_凝胶法向切断与断面应力标题.mp4'
for name in ['film.py','verify.py']:
 p=w/name;p.write_text(p.read_text('utf-8-sig').replace(old,new),'utf8')
p=w/'relink.jsx';p.write_text((w.parent/'chapter-six-outline-return/relink-orbit.jsx').read_text('utf8').replace('chapter-six-outline-return','chapter-seven-gel-title').replace('before-orbit.prproj','before-camera-match.prproj').replace('orbit-edits.json','edits.json'),'utf8')
(w/'edits.json').write_text(json.dumps([[107826,108551,old,new]],ensure_ascii=False),'utf8')
