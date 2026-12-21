from pathlib import Path
import json
import numpy as np

w=Path(__file__).resolve().parent
root=w.parents[1]
prev=w.parent/'chapter-seven-dust-right'
def load(path):return json.loads(path.read_text('utf8'))
def save(name,obj):(w/name).write_text(json.dumps(obj,ensure_ascii=False),'utf8')
scene=load(root/'examples/material-results/dust_rel_roll.scene.json')
previous=load(prev/'scene.json')
scene['settings']=previous['settings']
scene['objects']=previous['objects']
scene['objects'][0].update(position=[6,-3.5,1.15],angles=[180,0,0])
scene['elasticResult']['color']=2
save('roll.json',scene)
old=load(prev/'old.json')
old['eye']=load(prev/'poses.json')[661]['eye']
old['forward']=load(prev/'poses.json')[661]['forward']
save('flip.json',old)
def mount(file,js,out):
    page=file.read_text('utf8');a=page.index('window.beginCompound=');b=page.index('syncParameters();syncCameraUI();initialize();',a)
    (w/out).write_text(page[:a]+(w/js).read_text('utf8')+page[b:],'utf8')
mount(prev/'flight.html','roll.js','roll.html')
if (w/'bridge.js').exists():mount(prev/'rise.html','bridge.js','bridge.html')
(w/'render.cjs').write_text((prev/'render.cjs').read_text('utf8').replace('18734/tmp/chapter-seven-dust-right','18735/tmp/chapter-seven-dust-roll'),'utf8')
