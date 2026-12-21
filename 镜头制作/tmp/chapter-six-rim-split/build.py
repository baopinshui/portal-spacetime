from pathlib import Path
import json,math
w=Path('tmp/chapter-six-rim-split');parent=w.parent/'chapter-six-rim-speed/axial'
s=(parent/'scene.html').read_text('utf8')
a=s.rindex('  const {cfg,route,aim}='); b=s.index('  const P=ProperPortal',a)
d,n=json.JSONDecoder().raw_decode(s[a:].split('=',1)[1]);d['route']=d['route'][-2:]
s=s[:a]+'  const {cfg,route,aim}='+json.dumps(d,ensure_ascii=False)+';\n'+s[b:]
a=s.rindex('  const tr=geometry.proper.tracks[0];');b=s.index('};\n})();\nsyncParameters();',a);s=s[:a]+(w/'shot.js').read_text('utf8')+s[b:]
(w/'scene.html').write_text(s,'utf8')
r=(parent/'render.cjs').read_text('utf8').replace('range(0,550)','range(0,657)')
(w/'render.cjs').write_text(r,'utf8')
