import json, os, re
from pathlib import Path

w=Path(__file__).resolve().parent
c=Path(os.environ.get('PORTAL_RETURN_CACHE',Path(os.environ['TEMP'])/'portal-ch6-embedded-return'))
base=w.parent/'chapter-six-axis-flight'
route=json.loads((c/'route.json').read_text('utf8'))
s=(base/'scene.html').read_text('utf8')
a=s.index('  const rad=1.58',s.index('window.beginWait='))
b=s.index('  const film=document',a)
s=s[:a]+'  camera.setMode("free");const path='+json.dumps(route['frames'],separators=(',',':'))+';\n'+s[b:]
a=s.index('    const spread=ease(k,462,534)',a)
b=s.index('    draw(view,true)',a)
s=s[:a]+'    settings.fov=96;\n'+s[b:]
a=s.index('  return {eye,aim:f',a)
b=s.index('\n};',a)
s=s[:a]+'  return {width,height,frames:path.length,actual:[canvas.width,canvas.height]};'+s[b:]
s=s.replace('const height=Math.round(width*1080/1920);','const height=1080;')
(c/'scene.html').write_text(s,'utf8')
(c/'cache').mkdir(exist_ok=True)
r=(base/'render.cjs').read_text('utf8').replace("process.argv.includes('--half')?960:1920",'960').replace('range(0,1396)','range(0,670)')
(c/'left.cjs').write_text(r,'utf8')
inspect=(w.parent/'chapter-six-paper-question/read.jsx').read_text('utf-8-sig').replace('chapter-six-paper-question',w.name).replace('84400','85000')
(w/'live.jsx').write_text(inspect,'utf-8-sig')
