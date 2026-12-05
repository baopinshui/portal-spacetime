from pathlib import Path
import json

p = Path('tmp/rim-si')
old = Path('tmp/rim-limit')
shot = (old/'shot.js').read_text('utf-8-sig')
shot = shot.replace('const start=30884-28008,firstFrame=28008+start,endExclusive=31427;',
                    'const start=31427-28008,firstFrame=28008+start,endExclusive=33022;')
shot = shot.replace('const recovery=quintic((k-thinFrame+24)/24);', 'const recovery=1;')
(p/'shot.js').write_text(shot, 'utf8')
(p/'shape.json').write_text(json.dumps([dict(R=2,a=0,h=0)]*1595), 'utf8')
render = (old/'render.cjs').read_text('utf-8-sig')
render = render.replace('[0,40,98,150,199,230,250,259,260,261,320,425,500,info.frames-1]',
                        '[0,1,239,490,612,730,875,1000,1250,1594]')
(p/'render.cjs').write_text(render,'utf8')
(p/'shader.cjs').write_text("module.exports=require('../rim-stress-31/shader.cjs');\n",'utf8')
for name in ('glyph.png','scene.glsl'):
    (p/name).write_bytes((old/name).read_bytes())
state = (old/'state.jsx').read_text('utf-8-sig').replace('32500','33100').replace('30880','31426')
(p/'state.jsx').write_text(state,'utf8')
