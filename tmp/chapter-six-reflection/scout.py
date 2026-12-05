from pathlib import Path
import os, json, re
w=Path(__file__).resolve().parent
cache=Path(os.environ['TEMP'])/'portal-ch6-reflection';cache.mkdir(exist_ok=True)
base=w.parent/'chapter-six-axis-flight'
source=(base/'scene.html').read_text('utf8')
cfg=json.loads((w.parent/'chapter-six-intuition/delivery/scene.json').read_text('utf8'))
def instrument(m):
    s=m[0]
    key='if(uDebug==6){outColor=vec4(rayTime,q);return;}'
    if key not in s:return s
    i=s.find('void externalToThroat4(')
    if i<0:i=s.index('void main()')
    s=s[:i]+'int entry=-1, exitSide=-1, entryCount=0, rimSeen=0;\n'+s[i:]
    s=s.replace('rayPair=m/2;', 'if(entryCount==0)entry=m;entryCount++;rayPair=m/2;')
    s=s.replace('m+=2*rayPair;float kap=', 'm+=2*rayPair;if(exitSide<0)exitSide=m;float kap=')
    s=s.replace('totalSteps=iter+1;','totalSteps=iter+1;if(chart==3)rimSeen=1;')
    return s.replace(key,'''if(uDebug==60){bool ok=done&&!singular&&!failed&&!unresolvedMouth;
    int tag=entry<0?0:entry==0&&exitSide==0&&entryCount==1&&rimSeen==0?255:
       entry==0&&exitSide==1?64:entry==0&&exitSide==0?128:32;
    outColor=vec4(float(tag)/255.,float(nearestRow+1)/255.,ok?0.:1.,1.);return;}'''+key)
source=re.sub(r'<script[^>]*type="x-shader/[^"]+"[^>]*>[\s\S]*?</script>',instrument,source)
script=(w/'rig.js').read_text('utf8').replace('SCENE_DATA',json.dumps({k:cfg[k] for k in ('params','mouths','objects')},separators=(',',':'),ensure_ascii=False))
key='syncParameters();syncCameraUI();initialize();'
assert source.count(key)==1
(cache/'scene.html').write_text(source.replace(key,script+'\n'+key),'utf8')
runner=(base/'render.cjs').read_text('utf8')
runner=runner[:runner.index('const audit=')] + (w/'run.js').read_text('utf8') +runner[runner.index('ws.close();'):]
(cache/'render.cjs').write_text(runner,'utf8')
