from pathlib import Path
import json
import re

w=Path(__file__).resolve().parent
root=w.parents[1]
start,end=91702,92961
cuts=[[91702,92082,'第六节_分屏低速飞入B门两侧.mp4'],
      [92082,92432,'第六节_左侧出门近乎静止并暂停.mp4'],
      [92432,92961,'第六节_右侧回望远去的A门.mp4']]
checks=[-1,0,35,77,137,241,290,291,379,380,440,521,561,657,658,667,729,730,812,960,1060,1258]
if __name__=='__main__':
    earlier=w.parent/'chapter-six-question-orbit'
    route=json.loads((w/'route.json').read_text('utf8'))
    scene=json.loads((w.parent/'chapter-six-intuition/delivery/scene.json').read_text('utf8'))
    shot=(w/'shot.js').read_text('utf8').replace('/* ROUTE */',json.dumps(route,separators=(',',':'))).replace('/* SCENE */',json.dumps({k:scene[k] for k in ('params','mouths','objects')},ensure_ascii=False))
    html=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
    mark='syncParameters();syncCameraUI();initialize();'
    assert html.count(mark)==1
    (w/'scene.html').write_text(html.replace(mark,'(()=>{'+shot+'})();\n'+mark),'utf8')
    driver=(earlier/'render.cjs').read_text('utf8').replace('beginOrbit(','beginFork(').replace('orbitFrame(','forkFrame(').replace('range(0,938)','range(0,1259)')
    (w/'render.cjs').write_text(driver,'utf8')
    previous=w.parent/'chapter-six-center-speed'
    script=(previous/'install.jsx').read_text('utf-8-sig').replace(previous.name,w.name)
    script=script.replace('第六节_保留几何中心参考钟.mp4','第六节_半空绕行至静止B门.mp4')
    script=script.replace('a===90098&&b===90311','a===91170&&b===91778').replace('a<90840&&b>90282','a<92961&&b>91702')
    script=script.replace('90282*T','91702*T').replace('(90282-90098)','(91702-91170)').replace('!==90282','!==91702').replace('!==184','!==532')
    script=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps(cuts,ensure_ascii=False)+';',script)
    (w/'install.jsx').write_text(script,'utf-8-sig')
    script=(earlier/'proof.jsx').read_text('utf-8-sig').replace(earlier.name,w.name)
    script=re.sub(r'var frames=\[.*?\]', 'var frames='+str([start+k for k in checks]),script)
    (w/'proof.jsx').write_text(script,'utf-8-sig')
    (w/'program').mkdir(exist_ok=True)
