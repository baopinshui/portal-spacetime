from pathlib import Path
import json
p=Path('tmp/overhead-path-editor')
meta=json.loads((p/'source.json').read_text('utf8'))
picks=['path','rate','accel','now','t0','waiting','seg'];meta={k:meta[k] for k in picks}
poses=json.loads(Path('tmp/time-machine-smooth-overhead/new-poses.json').read_text('utf8'))
meta['tail']=[r['elapsed'] for r in poses[321:411]]
s=(p/'editor.template.html').read_text('utf8')
for tag,file in [('MODEL','model'),('DRAW','draw'),('APP','app')]:
 s=s.replace('/*__'+tag+'__*/',(p/(file+'.js')).read_text('utf8'))
s=s.replace('__REFERENCE__',json.dumps(meta,ensure_ascii=False,separators=(',',':')))
out=Path('剪辑/分镜/时间机器预演/过顶翻转_相机轨迹编辑器.html')
out.write_text(s,'utf8')
print(out, out.stat().st_size)
