from pathlib import Path
import sys,json
w=Path('tmp/side-label-clearance')
sys.path.insert(0,str(w.parent/'film-parameter-overlay'))
import make
d=w.parent/'film-parameter-overlay'
original=json.loads((d/'manifest.json').read_text('utf-8-sig'))
(w/'before.json').write_text(json.dumps(original,ensure_ascii=False),'utf8')
spans=make.all_runs()
def render(h):
 if h['i'] not in (92,93,94,95,96,97,109,110,111,112,113,126,127,128):return h
 i,a,states,box=next(s for s in spans if s[0]==h['i'] and s[1]<=h['a'] and s[1]+len(s[2])>=h['b'])
 assert list(box)==h['box']
 return make.encode((i,h['a'],states[h['a']-a:h['b']-a],box))
with make.ThreadPoolExecutor(4) as pool: updated=list(pool.map(render,original))
(w/'updated.json').write_text(json.dumps(updated,ensure_ascii=False),'utf8')
print('changed',sum(o['path']!=n['path'] for o,n in zip(original,updated)))
