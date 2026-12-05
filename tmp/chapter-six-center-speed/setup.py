from pathlib import Path
w=Path(__file__).resolve().parent
prev=w.parent/'chapter-six-reference-clock'
html=(prev/'desk.html').read_text('utf8')
def swap(old,new):
    global html
    assert html.count(old)==1,old
    html=html.replace(old,new)
swap('axes=[g.u,g.n,Z],N=4;','axes=[state.bodyRight,state.bodyNormal,Z],N=4;')
swap('uniform vec3 mouths[2],normals[2],cubeCentre;', 'uniform vec3 mouths[2],normals[2],cubeCentre,cubeBodyNormal;')
swap('clockTimes oneMouth boundsTex','clockTimes cubeBodyNormal oneMouth boundsTex')
swap('gl.uniform3fv(U.cubeCentre,toWorld(layout.cube));','gl.uniform3fv(U.cubeCentre,toWorld(layout.cube));gl.uniform3fv(U.cubeBodyNormal,rotDesk(layout.bodyNormal??A.n));')
swap('vec3 n=normals[0],u=vec3(-n.y,n.x,0.),p=o-cubeCentre;',
     'vec3 n=cubeBodyNormal,u=vec3(-n.y,n.x,0.),p=o-cubeCentre;')
swap('return max(signD*dot(o+d*nearT-mouths[0],n),signD*dot(o+d*farT-mouths[0],n))>0.;',
     'return max(signD*dot(o+d*nearT-mouths[0],normals[0]),signD*dot(o+d*farT-mouths[0],normals[0]))>0.;')
swap('      const construction=data.length/12;',(w/'marks.js').read_text('utf8')+'\n      const construction=data.length/12;')
swap('    if(material==25){','''    if(material==32||material==33){
      float facing=abs(dot(n,v)),edge=material==32?.57:.39;
      vec3 fill=material==32?vec3(1.,.96,.80):vec3(1.,.81,.45);
      color=vec4(mix(vec3(.32,.22,.12),fill,smoothstep(edge-.06,edge+.06,facing)),1.);return;
    }
    if(material==25){''')
(w/'desk.html').write_text(html,'utf8')
base,render=(prev/'story.js').read_text('utf8').split('function renderFilm(k,centerOnly=false){')
render=render.replace('referenceStory(k,centerOnly)','centerSpeedStory(k)').replace('2*k+Number(centerOnly)','k')
(w/'story.js').write_text(base+(w/'flight.js').read_text('utf8')+'\nfunction renderFilm(k){'+render,'utf8')
driver=(prev/'render.cjs').read_text('utf8')
a=driver.index('const states=');b=driver.index('ws.close();',a)
driver=driver[:a]+'''const states=await ev('Array.from({length:558},(_,i)=>centerSpeedStory(i).meta)');
fs.writeFileSync(path.join(dir,'states.json'),JSON.stringify(states));
const plate=k=>k<=39?0:Math.min(k,504);
const frames=scout?[0,98,146,201,229,258,280,323,400,450,504]:[...new Set(states.map((_,k)=>plate(k)))];
for(const k of frames){
  const file=path.join(out,'f'+String(k).padStart(4,'0')+'.jpg');
  if(!scout&&fs.existsSync(file))continue;
  const bytes=Buffer.from(await ev('renderFilm('+k+')'),'base64');
  fs.writeFileSync(file+'.part',bytes);fs.renameSync(file+'.part',file);
  if(!scout&&k%120===0)console.log(k);
}
'''+driver[b:]
(w/'render.cjs').write_text(driver,'utf8')
