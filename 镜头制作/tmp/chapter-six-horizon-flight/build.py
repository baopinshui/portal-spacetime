from pathlib import Path
import json,re
w=Path(__file__).resolve().parent;old=w.parent/'chapter-six-rim-split'
s=(old/'scene.html').read_text('utf8')
anchor='const {cfg,route,aim}=';a=s.rindex(anchor)+len(anchor);d,n=json.JSONDecoder().raw_decode(s[a:]);d['cfg']=json.loads((w/'configuration.json').read_text('utf8'));s=s[:a]+json.dumps(d,ensure_ascii=False)+s[a+n:]
a=s.rindex('  const old=route.at(-1)');b=s.index('};\n})();\nsyncParameters();',a)
last=json.loads((old/'full/scene.json').read_text('utf8'))['last']
shot=(w/'shot.js').read_text('utf-8-sig').replace('/* ROUTE */',(w/'route.json').read_text('utf8')).replace('/* LAST */',json.dumps(last))
(w/'scene.html').write_text(s[:a]+shot+s[b:],'utf8')
(w/'render.cjs').write_text((old/'render.cjs').read_text('utf8').replace('range(0,657)','range(0,702)'),'utf8')
