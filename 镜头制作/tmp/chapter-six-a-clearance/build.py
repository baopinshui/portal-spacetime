from pathlib import Path
import json
w=Path(__file__).resolve().parent
prev=w.parent/'chapter-six-intuition'
title=w.parent/'chapter-six-quadrants'
raw=(title/'scene.html').read_text('utf8')
start=raw.index('(()=>{const firstFrame=74965, deskIn='); end=raw.index('syncParameters();syncCameraUI();initialize();',start)
prev_shot=(prev/'shot.js').read_text('utf8')
begin=prev_shot.index('  const slow=')
endpose=prev_shot.index('  const top=pose(assembly)')
rig=prev_shot[begin:endpose]
ease=(w.parent/'chapter-five-matched-motion/timing.js').read_text('utf8').splitlines()[1]
s=(w/'follow.js').read_text('utf8').replace('/* incoming rig */',rig).replace('/* ease */',ease)
scene=json.loads((prev/'delivery/scene.json').read_text('utf8'))
native={k:scene[k] for k in ('params','mouths','objects')}
s=s.replace('/* existing scene */',json.dumps(native,ensure_ascii=False,separators=(',',':')))
html=raw[:start]+'(()=>{'+s+'})();\n'+raw[end:]
(w/'scene.html').write_text(html,'utf8')
# Offline frequency readback uses the final photon energy from the actual shade pass.
probe='''if(uDebug==60){float ratio=1./max(sourceEnergy,1.e-8);float v=floor(clamp(ratio,0.,3.9999)*16384.+.5);outColor=vec4(floor(v/256.)/255.,mod(v,256.)/255.,done&&events>0&&!unresolvedMouth&&!singular&&!failed?1.:0.,1.);return;}
  '''
needle='if(uDebug==6){outColor=vec4(rayTime,q);return;}'
assert html.count(needle)>=5
(w/'probe.html').write_text(html.replace(needle,probe+needle),'utf8')
run=(title/'render.cjs').read_text('utf8').replace("path.join(dir,'scene.html')","path.join(dir,mode==='probe'?'probe.html':'scene.html')")
run=run.replace("'beginSix('+JSON.stringify(process.argv.includes('--half')?960:1920)+')'","'beginFollow('+JSON.stringify(process.argv.includes('--half')?960:1920)+','+JSON.stringify(mode==='probe')+')'")
run=run.replace("'sixFrame('+i+')'","'followFrame('+i+')'").replace('range(0,393)','range(0,593)').replace("+'.jpg'", "+(mode==='probe'?'.png':'.jpg')")
run=run.replace("JSON.stringify(process.argv.includes('--half')?960:1920)","JSON.stringify(process.argv.includes('--quarter')?480:process.argv.includes('--half')?960:1920)")
(w/'render.cjs').write_text(run,'utf8')
