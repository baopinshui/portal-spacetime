from pathlib import Path
import json,re
w=Path(__file__).resolve().parent
root=w.parents[1]
hist=json.loads((root/'proper-portal/scene4-repro.json').read_text('utf8'))
hist['mouths']=hist['mouths'][:2]
hist['objects']=[o for o in hist['objects'] if o['id']!='loopClock']
hist['params'].update(a=0,h=0)
def instrument(m):
    s=m[0];key='if(uDebug==6){outColor=vec4(rayTime,q);return;}'
    if key not in s or 'bool ptCross(' not in s:return s
    s=s.replace('bool ptCross(', 'int testN=0,testTrans=0;bool ptCross(',1)
    s=s.replace('int target=2*pair+targetSide;PM outFrame','int target=2*pair+targetSide;if(target==0&&m==0)testN++;else testTrans++;PM outFrame')
    return s.replace(key,'if(uDebug==60){outColor=vec4(float(testN)/255.,float(nearestRow+1)/255.,(!done||singular||failed||unresolvedMouth)?1.:float(testTrans)/255.,1.);return;}'+key)
src=(w.parent/'chapter-six-axis-flight/scene.html').read_text('utf8')
src=re.sub(r'<script[^>]*type="x-shader/[^"]+"[^>]*>[\s\S]*?</script>',instrument,src)
i=src.index('(()=>{window.beginWait=');j=src.index('syncParameters();syncCameraUI();initialize();',i)
scout="""window.beginWait=async function(W){
  const h=HIST,c=h.camera,phi=.16*(c.coordinateTime-h.mouths[0].motion.reference);
  const H=1080;cancelAnimationFrame(raf);paused=true;studioExportSize=[W,H];resize();
  h.settings={...h.settings,step:.06,budget:1800,transferEnabled:false};setScene(h);
  await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
  const view={size:[W,H],origin:[0,0],rect:[0,0,W,H]};
  window.waitFrame=i=>{const off=[0,.003,.006,.009,.012,.014,.0155,.0165,.017][i],tang=0;
    const q=c.state.q.slice();q[0]+=off*Math.sin(phi)+tang*Math.cos(phi);q[2]+=off*Math.cos(phi)-tang*Math.sin(phi);
    camera.reset({chart:0,pair:0,q},c.E[2].slice(1),c.E[1].slice(1));camera.setMode('static');
    camera.coordinateTime=c.coordinateTime;camera.properTime=c.coordinateTime;settings.fov=h.settings.fov;settings.debug=60;
    draw(view,true);return canvas.toDataURL('image/png').split(',')[1];};return true;};
"""
(w/'probe.html').write_text(src[:i]+'(()=>{'+scout.replace('HIST',json.dumps(hist,separators=(',',':')))+'})();\n'+src[j:],'utf8')
runner=(w.parent/'chapter-six-axis-flight/render.cjs').read_text('utf8').replace("process.argv.includes('--half')?960:1920",'960')
(w/'render.cjs').write_text(runner,'utf8')
