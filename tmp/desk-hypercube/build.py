from pathlib import Path
d=Path('tmp/desk-hypercube');prev=Path('tmp/desk-side')
s=(prev/'scene.js').read_text(encoding='utf8')
idx=s.rindex('})();');s=s[:idx]+(d/'next.js').read_text(encoding='utf-8-sig')+'\n'+s[idx:];(d/'scene.js').write_text(s,encoding='utf8')
h=(prev/'desk.html').read_text(encoding='utf8').replace('function drawPaper(){return;', 'function drawPaper(){if(!window.showPaper)return;')
# Keep the original embedding film's flat sheet above the desk mat.
h=h.replace('world=vec3(position.x,ys);N=', 'world=vec3(position.x,ys)+vec3(0.,0.,.045);N=')
(d/'desk.html').write_text(h,encoding='utf8')
r=(prev/'render.cjs').read_text(encoding='utf8')
a=r.index('const titleData=');b=r.index('const end=',a)
r=r[:a]+'''const check=process.argv.includes('--check');
const frames=check?[0,184,312,375,455,540,608,687,833]:Array.from({length:834},(_,k)=>k);
'''+r[b:]
r=r.replace('drawProperties(\'+n','drawNext(\'+n').replace("'tail.mp4'","'sequence.mp4'")
(d/'render.cjs').write_text(r,encoding='utf8')
