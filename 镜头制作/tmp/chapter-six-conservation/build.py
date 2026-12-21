from pathlib import Path
import json,re
w=Path(__file__).resolve().parent
root=w.parents[1]
start,show,end=94255,94706,96269
assets=['第六节_推近A门与厚度复原.mp4','第六节_两条守恒律下的A门环绕.mp4','第六节_叠照与红叉退场.png','第六节_切向动量与有效势守恒.png']
checks=[-1,0,16,35,65,106,142,167,205,252,290,348,450,451,465,488,600,916,1200,1567,1840,2013]
if __name__=='__main__':
    earlier=w.parent/'chapter-six-conclusion-stack'
    ray=json.loads((w.parent/'chapter-six-b-fork/route.json').read_text('utf8'))['tracks'][1]
    saved=json.loads((w.parent/'chapter-six-intuition/delivery/scene.json').read_text('utf8'))
    cfg={k:saved[k] for k in ('params','mouths','objects')}
    shot=(w/'shot.js').read_text('utf8').replace('/* CONFIG */',json.dumps(dict(cfg=cfg,last=ray[-1],prev=ray[-2]),ensure_ascii=False))
    src=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
    mark='syncParameters();syncCameraUI();initialize();'
    assert src.count(mark)==1
    (w/'scene.html').write_text(src.replace(mark,'(()=>{'+shot+'})();\n'+mark),'utf8')
    driver=(earlier/'render.cjs').read_text('utf8').replace('beginRecap(','beginLaws(').replace('recapFrame(','lawsFrame(').replace('range(0,1294)','range(0,2014)')
    (w/'render.cjs').write_text(driver,'utf8')
    (w/'program').mkdir(exist_ok=True)
    proof=(earlier/'proof.jsx').read_text('utf-8-sig').replace(earlier.name,w.name)
    proof=re.sub(r'var frames=\[.*?\]','var frames='+str([start+k for k in checks]),proof)
    (w/'proof.jsx').write_text(proof,'utf-8-sig')
