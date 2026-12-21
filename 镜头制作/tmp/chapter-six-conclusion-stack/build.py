import json
from pathlib import Path
import re
w=Path(__file__).resolve().parent
root=w.parents[1]
start,quote,stack,cross,end=92961,93317,93660,93938,94255
first=stack+9
second=stack+146
base='第六节_右屏展开与静态环绕A门.mp4'
assets=[base,'第六节_惯性门扫物体的原结论回放.mp4','第六节_相对转轴速度的猜想回顾.png','第六节_相对圆心动量的猜想回顾.png','第六节_非惯性门回顾红叉.png']
checks=[-1,0,38,84,206,355,356,378,418,530,698,699,732,817,886,965,976,977,1001,1059,1199,1293]
if __name__=='__main__':
    route=json.loads((w.parent/'chapter-six-b-fork/route.json').read_text('utf8'))['tracks'][1]
    scene=json.loads((w.parent/'chapter-six-intuition/delivery/scene.json').read_text('utf8'))
    cfg={k:scene[k] for k in ('params','mouths','objects')}
    script=(w/'scene.js').read_text('utf8').replace('/* CONFIG */',json.dumps(dict(cfg=cfg,last=route[-1],prev=route[-2]),ensure_ascii=False))
    html=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
    mark='syncParameters();syncCameraUI();initialize();'
    assert html.count(mark)==1
    (w/'scene.html').write_text(html.replace(mark,'(()=>{'+script+'})();\n'+mark),'utf8')
    driver=(w.parent/'chapter-six-b-fork/render.cjs').read_text('utf8').replace('beginFork(','beginRecap(').replace('forkFrame(','recapFrame(').replace('range(0,1259)','range(0,1294)')
    (w/'render.cjs').write_text(driver,'utf8')
    script=(w.parent/'chapter-six-b-fork/proof.jsx').read_text('utf-8-sig').replace('chapter-six-b-fork',w.name)
    script=re.sub(r'var frames=\[.*?\]','var frames='+str([start+k for k in checks]),script)
    (w/'proof.jsx').write_text(script,'utf-8-sig')
