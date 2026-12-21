from pathlib import Path
from shutil import copyfile
d=Path('tmp/desk-half');src=Path('tmp/desk-flight')
for dst,orig in [(d,src),(d/'lead',src/'lead')]:
 h=(orig/'desk.html').read_text(encoding='utf8')
 # Apply the model transform around the center of the sheet resting on the desk.
 # Keep material coordinates in paper units, and lighting/shadow positions in world units.
 anchor='vec3(0.,stock.w+1.57079632679*stock.y,.045-stock.y)'
 marker='  if(shadowPass){gl_Position=lightMatrix'
 assert h.count(marker)==1
 h=h.replace('out vec3 world,N;', 'out vec3 world,N,unscaledPaper;').replace('in vec3 world,N;', 'in vec3 world,N,unscaledPaper;')
 h=h.replace(marker,'  unscaledPaper=world;\n  if(kind!=0)world=mix('+anchor+',world,.5);\n'+marker)
 h=h.replace('dot(N,eye-world-vec3(0.,0.,paperLift))','dot(N,(2.*eye-'+anchor+')-world-vec3(0.,0.,paperLift))')
 a=h.index('  float cut=build.x,guide=');b=h.index('  float hemi=',a)
 h=h[:a]+h[a:b].replace('world.','unscaledPaper.')+h[b:]
 h=h.replace('stadium(world.xy,stock.x*build.x)','stadium(unscaledPaper.xy,stock.x*build.x)')
 (dst/'desk.html').write_text(h,encoding='utf8')
 s=(orig/'scene.js').read_text(encoding='utf-8-sig')
 if dst==d:
  a='   cam.eye[2]+=lift;cam.target[2]+=lift;'
  assert a in s
  s=s.replace(a,a+'''
   const origin=[0,Y+bend/2,.045-h],view=sub(cam.eye,cam.target);
   const aim=mix(cam.target,mix(origin,cam.target,.5),ease(0,36,k));
   const entry=1-ease(160,316,k),exit=ease(895,965,k);
   cam.target=aim;
   cam.eye=add(aim,view.map((v,i)=>v*(.5+.5*entry+(i===2?.015:.24)*exit)));
''')
 (dst/'scene.js').write_text(s,encoding='utf8')
 copyfile(orig/'render.cjs',dst/'render.cjs')
