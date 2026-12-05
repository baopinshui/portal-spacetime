from pathlib import Path
w=Path(__file__).resolve().parent
old=w.parent/'chapter-six-axis-limit'
html=(old/'desk.html').read_text('utf8')
def swap(a,b):
    global html
    assert html.count(a)==1,a
    html=html.replace(a,b)
swap('      const construction=data.length/12;', (w/'clocks.js').read_text('utf8')+'\n      const construction=data.length/12;')
swap('for(let i=0;i<2;i++){\n          const g=gates[i],tint=colors[i];','for(let i=0;i<(state.single?1:2);i++){\n          const g=gates[i],tint=colors[i];')
swap('if(radius>.004)for(let i=0;i<2;i++){','if(radius>.004)for(let i=0;i<(state.single?1:2);i++){')
swap('uniform float inkOpacity;','uniform float inkOpacity,axisAlpha,dialHalf;uniform vec3 clockTimes;uniform bool oneMouth;')
swap("const names='boundsTex","const names='axisAlpha dialHalf clockTimes oneMouth boundsTex")
swap('    if(layout){\n      const [A,B]=layout.gates;','''    const emptyExit=layout?.single && window.portalPass;
    gl.uniform1f(U.axisAlpha,layout?.axisAlpha??0);
    gl.uniform1f(U.dialHalf,emptyExit?0:(layout?.clockHalf??0)*desk.scale);
    gl.uniform3fv(U.clockTimes,layout?.times??[0,0,0]);gl.uniform1i(U.oneMouth,layout?.single?1:0);
    if(layout && !emptyExit){
      const [A,B]=layout.gates;''')
swap('gl.uniform1f(U.rimScale,layout.open);','gl.uniform1f(U.rimScale,Math.max(.001,layout.radius/1.21));')
swap('    vec3 q=o-mouths[i],n=normals[i];','    if(i==1&&oneMouth)break;\n    vec3 q=o-mouths[i],n=normals[i];')
swap('vec3 q=mouths[i]-o;float den=dot(d,normals[i]);','if(i==1&&oneMouth)return noHit;\n  vec3 q=mouths[i]-o;float den=dot(d,normals[i]);')
swap('bool cubeBlocked(vec3 o,vec3 d,float t){return halfBox>0.&&(piece(o,d,t,0)||piece(o,d,t,1));}', '''
bool cubeBlocked(vec3 o,vec3 d,float t){
  if(halfBox>0.)return piece(o,d,t,0)||piece(o,d,t,1);
  if(dialHalf<=.001)return false;
  vec3 n=normals[0],u=vec3(-n.y,n.x,0.),rel=o-mouths[0];
  vec3 q=vec3(dot(rel,u),dot(rel,n),rel.z),v=vec3(dot(d,u),dot(d,n),d.z);
  float halfDepth=.15*dialHalf,nearT=.0001*roomScale,farT=t;
  if(v.y==0.){if(abs(q.y)>halfDepth)return false;}
  else{
    vec2 ends=(vec2(-halfDepth,halfDepth)-q.y)/v.y;
    nearT=max(nearT,min(ends.x,ends.y));farT=min(farT,max(ends.x,ends.y));
  }
  if(nearT>=farT)return false;
  float a=dot(v.xz,v.xz);
  for(int i=0;i<3;i++){
    vec2 p=q.xz-vec2(.5*float(i)*aperture,0.);
    if(a==0.){if(dot(p,p)<dialHalf*dialHalf)return true;continue;}
    float det=p.x*v.z-p.y*v.x,h=a*dialHalf*dialHalf-det*det;
    if(h<=0.)continue;
    float middle=-dot(p,v.xz),span=sqrt(h);
    if(max(a*nearT,middle-span)<min(a*farT,middle+span))return true;
  }
  return false;
}''')
swap('uniform vec2 cageState;uniform int sliceMode;',(w/'dial.glsl').read_text('utf8')+'\nuniform vec2 cageState;uniform int sliceMode;')
swap('    if(material==25){color=vec4(albedo*(.93+.07*max(n.z,0.)),1.);return;}', '''
    if(material==25){color=vec4(albedo*(.93+.07*max(n.z,0.)),axisAlpha);return;}
    if(material>=26&&material<=28){
      color=vec4(analogDial(uv,clockTimes[material-26])*(.949+.051*abs(dot(n,v))),1.);return;
    }''')
swap('    if(gateState.count){', '    if(gateState.count && !emptyExit){')
swap('gl.drawArrays(gl.TRIANGLES,gateState.construction,end-gateState.construction);','''gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
        gl.drawArrays(gl.TRIANGLES,gateState.construction,end-gateState.construction);gl.disable(gl.BLEND);''')
(w/'desk.html').write_text(html,'utf8')
drv=(old/'render.cjs').read_text('utf8').replace("'film.js'","'story.js'")
i=drv.index('const keys=');j=drv.index('for(const i of frames)',i)
drv=drv[:i]+'''const keys=Array.from({length:1334},(_,i)=>i);
const states=await ev('Array.from({length:1334},(_,i)=>flipStory(i).meta)');
fs.writeFileSync(path.join(dir,'states.json'),JSON.stringify(states));
const plate=k=>k>=1049?1049:k>=548&&k<555?548:k>=875&&k<889?875:k;
fs.writeFileSync(path.join(dir,'plates.json'),JSON.stringify(keys.map(plate)));
const frames=scout?[0,100,156,225,263,300,337,395,494,548,610,665,712,775,827,875,1049]:[...new Set(keys.map(plate))];
'''+drv[j:]
drv=drv.replace("scout?'scout':'frames'","scout?'dial-scout':'dial-frames'")
drv=drv.replace(" if(!scout&&fs.existsSync(file))continue;",""" if(!scout&&fs.existsSync(file))continue;
 if(i<=499){const previous=path.join(dir,scout?'scout':'frames',path.basename(file));
   if(fs.existsSync(previous)){if(!fs.existsSync(file))fs.linkSync(previous,file);continue;}}
""")
(w/'render.cjs').write_text(drv,'utf8')
