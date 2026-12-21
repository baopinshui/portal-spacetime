from pathlib import Path
import json,os,re
w=Path(__file__).resolve().parent;prev=w.parent/'chapter-six-light-approach'
old=Path(os.environ['TEMP'])/'portal-ch6-light-approach'
route=json.loads((w/'route.json').read_text());route['previousRays']=json.loads((old/'rays.json').read_text())
(w/'paper-route.json').write_text(json.dumps(route,separators=(',',':')),'utf8')
s=(prev/'paper.js').read_text('utf8').split('  return window.paperFrame=k=>')[0]+(w/'paper_motion.js').read_text('utf8')
(w/'paper.js').write_text(s,'utf8')
s=(prev/'paper.cjs').read_text('utf8').replace("path.join(os.tmpdir(),'portal-ch6-light-approach')",'dir')
s=s.replace("path.join(cache,'route.json')","path.join(cache,'paper-route.json')").replace("fs.readFileSync(path.join(cache,'rays.json'),'utf8')","JSON.stringify(JSON.parse(fs.readFileSync(path.join(cache,'rays.json'),'utf8')).rays)")
s=re.sub(r'const ks=.*?;\n',"const ks=process.argv.includes('--scout')?[0,25,70,110,151,175,220,250,288,316,350,385,405,419,450]:Array.from({length:451},(_,i)=>i);\n",s)
(w/'paper.cjs').write_text(s,'utf8')
