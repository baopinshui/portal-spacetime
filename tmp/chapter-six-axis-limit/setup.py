from pathlib import Path
import re

w=Path(__file__).resolve().parent
prior=w.parent/'chapter-six-quoted-rule'
html=(w.parent/'chapter-six-thought-sweep/desk.html').read_text('utf8')
def insert(source, match, addition):
    assert source.count(match)==1,match
    return source.replace(match,addition+'\n'+match)
html=insert(html,'      const solid=data.length/12;', (w/'geometry.js').read_text('utf8'))
html=insert(html,'    if(material==23){','    if(material==25){color=vec4(albedo*(.93+.07*max(n.z,0.)),1.);return;}')
html=html.replace('return {rings,solid,all:', 'return {rings,solid,construction,projected,all:')
html=html.replace('gateState.rings=m.rings;', 'gateState.rings=m.rings;gateState.construction=m.construction;gateState.projected=m.projected;')
html=html.replace('gl.drawArrays(gl.TRIANGLES,0,window.portalPass?gateState.solid:gateState.count);','''
      gl.drawArrays(gl.TRIANGLES,0,gateState.construction);
      if(!window.portalPass)gl.drawArrays(gl.TRIANGLES,gateState.solid,gateState.count-gateState.solid);
      if(gateState.solid>gateState.construction){
        // Construction lines can extend outside the room. Only the explanatory
        // subjects (doors and block) occlude them in the illustration.
        gl.clear(gl.DEPTH_BUFFER_BIT);gl.colorMask(false,false,false,false);
        gl.drawArrays(gl.TRIANGLES,0,gateState.construction);
        if(!window.portalPass)gl.drawArrays(gl.TRIANGLES,gateState.solid,gateState.count-gateState.solid);
        gl.colorMask(true,true,true,true);
        const end=window.portalPass?gateState.projected:gateState.solid;
        gl.drawArrays(gl.TRIANGLES,gateState.construction,end-gateState.construction);
      }''')
(w/'desk.html').write_text(html,'utf8')
film=(prior/'film.js').read_text('utf8')
film=film.replace('const view={eye:[.45,-10.8,6.7],target:[0,.3,1.02],fov:34};','const state=axisStory(frame),view=state.view;')
film=film.replace('const offset=-169*.018+frame*.0065;', 'const offset=-169*.018+316*.0065;')
film=film.replace('const layout={gates,cube,half,radius:R','const layout={axis:state.axis,view,gates,cube,half,radius:R')
(w/'film.js').write_text((w/'axis.js').read_text('utf8')+'\n'+film,'utf8')
driver=(prior/'render.cjs').read_text('utf8').replace('../chapter-six-thought-sweep/desk.html','desk.html')
driver=driver.replace('const frames=scout?[0,56,112,145,169,193,242,316]:Array.from({length:317},(_,i)=>i);', '''
const keys=Array.from({length:860},(_,i)=>i);
const states=await ev('Array.from({length:860},(_,i)=>axisStory(i))');
fs.writeFileSync(path.join(dir,'states.json'),JSON.stringify(states));
const plate=k=>k<=6?0:k<80?k:k<=158?80:k<=229?k:k<=248?229:k<=306?k:k<=327?306:k<=400?k:k<=421?400:Math.min(k,484);
const frames=scout?[0,48,80,205,229,285,340,400,484]:[...new Set(keys.map(plate))];
fs.writeFileSync(path.join(dir,'plates.json'),JSON.stringify(keys.map(plate)));
''')
(w/'render.cjs').write_text(driver,'utf8')
