from pathlib import Path
import json,re

w=Path(__file__).resolve().parent
root=w.parents[1]
old=w.parent/'chapter-six-roll-flight'
start,split,end=97354,98492,99299
cuts=[(start,split,'第六节_相机刹停与双门同步翻转.mp4'),(split,end,'第六节_薄门的纯法向平动加速.mp4')]
overlay='第六节_同步翻转与法向加速推导.mov'
checks=[-1,0,50,104,191,355,409,540,620,702,827,947,1050,1137,1138,1188,1250,1362,1467,1605,1754,1860,1944]
if __name__=='__main__':
    cfg=json.loads((w.parent/'chapter-six-intuition/delivery/scene.json').read_text('utf8'))
    cfg={k:cfg[k] for k in ('params','mouths','objects')}
    cfg['mouths'][0]=json.loads((w.parent/'chapter-six-normal-roll/delivery/scene.json').read_text('utf8'))['mouth']
    last=json.loads((old/'delivery/scene.json').read_text('utf8'))['samples'][-1][1]
    s=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
    entry='syncParameters();syncCameraUI();initialize();'
    assert s.count(entry)==1
    shot=(w/'shot.js').read_text('utf8').replace('/* CONFIG */',json.dumps(dict(cfg=cfg,last=last),ensure_ascii=False))
    (w/'scene.html').write_text(s.replace(entry,'(()=>{'+shot+'})();\n'+entry),'utf8')
    (w/'render.cjs').write_text((old/'render.cjs').read_text('utf8').replace('range(0,1085)','range(0,1945)').replace('beginRoll(','beginMatched(').replace('rollFrame(','matchedFrame('),'utf8')
    (w/'encode.py').write_text((old/'encode.py').read_text('utf8'),'utf8')
    (w/'program').mkdir(exist_ok=True)
    proof=(old/'proof.jsx').read_text('utf-8-sig').replace(old.name,w.name)
    (w/'proof.jsx').write_text(re.sub(r'var frames=\[.*?\]','var frames='+str([start+k for k in checks]),proof),'utf-8-sig')
