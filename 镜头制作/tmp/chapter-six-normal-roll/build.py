from pathlib import Path
import json
import math
import re

w = Path(__file__).resolve().parent
root = w.parents[1]
old = w.parent/'chapter-six-conservation'
start, end, lead = 96269, 96985, 24
names = ['第六节_A门正面停止翻转与匀速滚转.mp4','第六节_滚转门的守恒律化简.mov']
checks = [-26,-25,-24,-12,-1,0,20,46,85,125,170,225,275,315,390,505,560,715]
if __name__ == '__main__':
    cfg = json.loads((w.parent/'chapter-six-intuition/delivery/scene.json').read_text('utf8'))
    saved = json.loads((old/'delivery/scene.json').read_text('utf8'))['samples'][-1][1]
    cam_path = json.loads((w.parent/'chapter-six-b-fork/route.json').read_text('utf8'))['tracks'][1]
    dt = cam_path[-1]['T']-cam_path[-2]['T']
    # Continue the orbital rig, whose center includes the small carried flight displacement.
    delta = [(j-i)*22 for i,j in zip(cam_path[-2]['state']['q'],cam_path[-1]['state']['q'])]
    config = dict(cfg={k:cfg[k] for k in ('params','mouths','objects')},saved=saved,dt=dt,delta=delta)
    script = (w/'shot.js').read_text('utf8').replace('/* CONFIG */',json.dumps(config))
    src = (root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
    mark = 'syncParameters();syncCameraUI();initialize();'
    assert src.count(mark)==1
    (w/'scene.html').write_text(src.replace(mark,'(()=>{'+script+'})();\n'+mark),'utf8')
    driver=(old/'render.cjs').read_text('utf8').replace('beginLaws(', 'beginRoll(').replace('lawsFrame(', 'rollFrame(').replace('range(0,2014)',f'range(0,{end-start})')
    (w/'render.cjs').write_text(driver,'utf8')
    (w/'program').mkdir(exist_ok=True)
    proof=(old/'proof.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    (w/'proof.jsx').write_text(re.sub(r'var frames=\[.*?\]','var frames='+str([start+k for k in checks]),proof),'utf-8-sig')
