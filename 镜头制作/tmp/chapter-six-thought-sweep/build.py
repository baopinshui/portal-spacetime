from pathlib import Path
import re

w=Path(__file__).resolve().parent
model=w.parent/'desk-portal-light'
src=(model/'desk.html').read_text('utf8')
template=(w.parents[1]/'剪辑/场景模板/绿板桌面/desk.html').read_text('utf8')
# The earlier tabletop contains the exact checker cube and its split mesh,
# plus an AB coil that belongs only to the fourth chapter.
i=src.index('  // A single open copper helix;')
j=src.index('  const ink=[',i)
src=src[:i]+src[j:]
i=src.index('    const start=desk.casters[0]')
j=src.index('    const ring=',i)
src=src[:i]+"    tree(desk.data,[[0,desk.casters[0]+desk.casters[1]]]);\n"+src[j:]
src=src.replace('gl.uniform1i(U.coilRoot,coil);','')
src=re.sub(r'bool fixedBlock\(vec3 o,vec3 d,float t\)\{.*?\n\}', 'bool fixedBlock(vec3 o,vec3 d,float t){return staticBlock(o,d,t,0);}',src,flags=re.S)
start='const inkCanvas=document.createElement('
end='gl.uniform1f(U.inkOpacity,.16);'
def material(s):return s[s.index(start):s.index(end)+len(end)]
src=src.replace(material(src),material(template))
assert 'if(!window.showPaper)return;' in src
(w/'desk.html').write_text(src,'utf8')
prior=(model/'composite.js').read_text('utf8')
i=prior.index('    if(layout.open>.002){')
j=prior.index('    ctx.globalAlpha=1;ctx.drawImage',i)
shot=(w/'shot.js').read_text('utf8').replace('PORTAL_VIEWS',prior[i:j])
(w/'film.js').write_text(shot,'utf8')
r=(model/'render.cjs').read_text('utf8')
i=r.index('const encoded=')
j=r.index('for(const i of frames)',i)
r=r[:i]+"""await ev(fs.readFileSync(path.join(dir,'film.js'),'utf8')+';void 0');
const scout=process.argv.includes('--scout'),out=path.join(dir,scout?'scout':'frames');fs.mkdirSync(out,{recursive:true});
const frames=scout?[0,56,112,145,169,193,242,316]:Array.from({length:317},(_,i)=>i);
"""+r[j:]
(w/'render.cjs').write_text(r,'utf8')
