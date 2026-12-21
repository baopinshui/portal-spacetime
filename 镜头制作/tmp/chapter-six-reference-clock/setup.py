from pathlib import Path
w=Path(__file__).resolve().parent
prev=w.parent/'chapter-six-flip-clocks'
html=(prev/'desk.html').read_text('utf8')
def patch(old,new):
    global html
    assert html.count(old)==1,old
    html=html.replace(old,new)
patch('for(const [idx,r] of state.radii.entries()){','for(const [idx,r] of state.radii.entries()){\n          if(idx>=state.dialCount)break;')
patch('rimColors[p-1],M.metal);','rimColors[p-1],29+idx);')
patch('uniform vec3 clockTimes;uniform bool oneMouth;','uniform vec3 clockTimes,dialLight;uniform int dialCount;uniform bool oneMouth;')
patch("const names='axisAlpha dialHalf clockTimes","const names='dialCount dialLight axisAlpha dialHalf clockTimes")
patch('gl.uniform3fv(U.clockTimes,layout?.times??[0,0,0]);','''gl.uniform3fv(U.dialLight,layout?.highlight??[0,0,0]);gl.uniform1i(U.dialCount,layout?.dialCount??0);
    gl.uniform3fv(U.clockTimes,layout?.times??[0,0,0]);''')
patch('    vec2 p=q.xz-vec2(.5*float(i)*aperture,0.);','    if(i>=dialCount)break;\n    vec2 p=q.xz-vec2(.5*float(i)*aperture,0.);')
patch('int material=int(surface.w+.5);','''int material=int(surface.w+.5);
    int bezelID=material>=29&&material<=31?material-29:-1;
    if(bezelID>=0)material=4;''')
patch('color=vec4(analogDial(uv,clockTimes[material-26])*(.949+.051*abs(dot(n,v))),1.);return;',
'''int idx=material-26;
      float active=dialLight[idx],other=max(max(dialLight.x,dialLight.y),dialLight.z)-active;
      vec3 face=analogDial(uv,clockTimes[idx])*(.949+.051*abs(dot(n,v)));
      color=vec4(face*(1.-.22*other)*mix(vec3(1.),vec3(1.04,1.015,.86),active),1.);return;'''.replace('active','selectedClock'))
patch('    color=vec4(focusOnly?mix(vec3(.055,.072,.075),deskColor,.29):deskColor,1.);',
'''    if(bezelID>=0){
      float lit=dialLight[bezelID];
      float sculpt=.78+.22*abs(dot(n,v));
      deskColor=mix(deskColor,vec3(1.,.79,.27)*sculpt+.08*deskColor,lit);
    }
    color=vec4(focusOnly?mix(vec3(.055,.072,.075),deskColor,.29):deskColor,1.);''')
(w/'desk.html').write_text(html,'utf8')
story=(prev/'story.js').read_text('utf8')
original,renderer=story.split('function renderFilm(k){')
renderer=renderer.replace('flipStory(k)','referenceStory(k,centerOnly)').replace('window.tableFrame=k;','window.tableFrame=2*k+Number(centerOnly);')
(w/'story.js').write_text(original+(w/'orbit.js').read_text('utf8')+'\nfunction renderFilm(k,centerOnly=false){'+renderer,'utf8')
driver=(prev/'render.cjs').read_text('utf8')
a=driver.index('const scout=');b=driver.index('ws.close();',a)
driver=driver[:a]+'''const scout=process.argv.includes('--scout'),out=path.join(dir,scout?'scout':'frames');
fs.mkdirSync(out,{recursive:true});
const states=await ev('Array.from({length:664},(_,i)=>referenceStory(i).meta)');
fs.writeFileSync(path.join(dir,'states.json'),JSON.stringify(states));
const frames=scout?[0,72,224,261,337,410,450,548,578,605,611]:Array.from({length:612},(_,k)=>k);
for(const k of frames){
  const passes=states[k].remove>0&&states[k].remove<1?[false,true]:[false];
  for(const centerOnly of passes){
    const file=path.join(out,(centerOnly?'center':'f')+String(k).padStart(4,'0')+'.jpg');
    if(!scout&&fs.existsSync(file))continue;
    const bytes=Buffer.from(await ev('renderFilm('+k+','+centerOnly+')'),'base64');
    fs.writeFileSync(file+'.part',bytes);fs.renameSync(file+'.part',file);
  }
  if(!scout&&k%120===0)console.log(k);
}
'''+driver[b:]
(w/'render.cjs').write_text(driver,'utf8')
