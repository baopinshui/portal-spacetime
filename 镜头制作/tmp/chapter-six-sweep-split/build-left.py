from pathlib import Path
import json
w=Path(__file__).resolve().parent
s=(w.parent/'chapter-six-b-reveal/scene.html').read_text('utf8')
a=s.index('(()=>{window.beginFollow=');b=s.index('syncParameters();syncCameraUI();initialize();',a)
scene=json.loads((w.parent/'chapter-six-intuition/delivery/scene.json').read_text('utf8'))
left=(w/'left.js').read_text('utf-8-sig').replace('SCENE',json.dumps({n:scene[n] for n in ('params','mouths','objects')},ensure_ascii=False))
(w/'scene.html').write_text(s[:a]+'(()=>{'+left+'})();\n'+s[b:],'utf8')
r=(w.parent/'chapter-six-b-reveal/render.cjs').read_text('utf8').replace('out=path.join(dir,mode)',"out=path.join(dir,'cache',mode)").replace("path.join(dir,'chrome-')","path.join(dir,'cache','chrome-')").replace("process.argv.includes('--quarter')?480:process.argv.includes('--half')?960:1920","process.argv.includes('--half')?480:960").replace('beginFollow(','beginWait(').replace('range(511,1024)','range(0,543)').replace('transitFrame(','waitFrame(')
(w/'render-left.cjs').write_text(r,'utf8')
