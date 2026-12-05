from pathlib import Path
from shutil import copyfile
d=Path('tmp/desk-flight'); lead=d/'lead';lead.mkdir(exist_ok=True)
for src,dst in [(Path('tmp/desk-hypercube'),lead),(Path('tmp/desk-construction'),d)]:
 h=(src/'desk.html').read_text(encoding='utf8')
 start=h.index('  float shade=.55+');end=h.index('  paper=mix(paper',start)
 h=h[:start]+'''  float shade=.66+.18*hemi+.155*(1.-exp(-direct*1.9))-.32*cavity;
  float grain=noisePaper(tex*.85)*.092+noisePaper(tex*.17+vec2(.42,.66))*.035;
  vec3 paper=vec3(.981,.975,.939)*shade+grain;
'''+h[end:]
 if dst==d:
  h=h.replace('uniform bool upperPart;', 'uniform bool upperPart;\nuniform float paperLift;').replace('uniform float ink,fold;', 'uniform float ink,fold,paperLift;')
  h=h.replace('  if(shadowPass){gl_Position=lightMatrix', '  if(kind!=0)world.z+=paperLift;\n  if(shadowPass){gl_Position=lightMatrix')
  h=h.replace('-n.z*world.z/h','-n.z*(world.z-paperLift-.045)/h').replace("upperPart'.split","upperPart paperLift'.split")
  h=h.replace('gl.uniform1f(U.fold,s.fold);','gl.uniform1f(U.paperLift,s.lift||0);gl.uniform1f(U.fold,s.fold);').replace('shadowKey=[s.fold,','shadowKey=[s.lift,s.fold,')
 (dst/'desk.html').write_text(h,encoding='utf8')
 r=(src/'render.cjs').read_text(encoding='utf8')
 if dst==lead:
  copyfile(src/'scene.js',lead/'scene.js')
  r=r.replace('length:834},(_,k)=>k','length:334},(_,k)=>500+k')
 else:
  a=r.index('const frames=');b=r.index('const end=',a)
  r=r[:a]+'''const frames=check?[0,111,216,288,335,365,405,441,473,510,555,601,634,662,692,719,749,778,798,812,833,855,880,906,935,975,1030,1105]:Array.from({length:1124},(_,k)=>k);
'''+r[b:]
 (dst/'render.cjs').write_text(r,encoding='utf8')
