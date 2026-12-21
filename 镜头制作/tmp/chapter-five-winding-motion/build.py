from pathlib import Path
import json, math, re

w = Path(__file__).resolve().parent
root = w.parent.parent
prev = w.parent/'chapter-five-embedding-front'
desk = (prev/'scene.html').read_text('utf8')
def edit(src, a, b):
    assert src.count(a) == 1, a
    return src.replace(a,b)

# The surface is the previous shot's stadium collar, at the same desk scale.
# Use polar material coordinates on the flat leaves so their outer edges and
# the fold stay put while a true rotating opening meets the moving collar.
desk = edit(desk, "  range('sheet',()=>{", """
  for (const side of [-1,1]) range(side>0?'windTop':'windBottom',()=>{
    const angles=Array.from({length:384},(_,i)=>i*Math.PI/192);
    for(const x of [-X,X])for(const y of [-Y,Y])angles.push((Math.atan2(y,x)+Math.PI*2)%(Math.PI*2));
    angles.sort((a,b)=>a-b);angles.push(2*Math.PI);
    for(let i=1;i<angles.length;i++)quads(1,1,(u,v)=>{
      const t=angles[i-1+u],x=Math.cos(t),y=Math.sin(t);
      return [x,v,y,0,0,side,0,0];
    });
  });
  range('windFold',()=>quads(1,72,(u,v)=>[(2*u-1)*X,v*Math.PI*h,0,0,0,0,(2*u-1)*X,v*Math.PI*h]));
  range('sheet',()=>{""")
desk = edit(desk,'quads(i%2===1?80:2,28,(u,v)=>','quads(i%2===1?80:16,80,(u,v)=>')
desk = edit(desk,'straight=2*28*6','straight=16*80*6')
desk = edit(desk,'uniform int kind;\nuniform bool shadowPass;', 'uniform int kind;\nuniform vec4 winding;uniform float leafAlpha;\nuniform bool shadowPass;')
desk = edit(desk,'out vec3 world,N,unscaledPaper;', 'out vec3 world,N,unscaledPaper;out float upperWeight,innerEdge;')
desk = edit(desk,'in vec3 world,N,unscaledPaper;', 'in vec3 world,N,unscaledPaper;in float upperWeight,innerEdge;uniform float leafAlpha;uniform vec4 winding;')
desk = edit(desk,'    float edgeDist=min(stock.z-abs(unscaledPaper.x),min(uv.y+2.*stock.w,3.14159265*h+2.*stock.w-uv.y));',
'''    float edgeDist=abs(leaf)>.99?min(stock.z*(1.+.29*winding.z)-abs(unscaledPaper.x),stock.w*(1.+.88*winding.z)+unscaledPaper.y):stock.z*(1.+.29*winding.z)-abs(unscaledPaper.x);''')
desk = edit(desk,'  uv=chart;world=position;', '  upperWeight=0.;innerEdge=1.;uv=chart;world=position;')
desk = edit(desk,'  if(kind!=0)world.z+=paperLift;', """
  if(kind==1 && abs(normal.z)>.5){
    bool top=normal.z>0.;float angle=top?winding.y:winding.x;
    vec2 d=position.xz;float c=cos(angle),s=sin(angle);
    vec2 q=abs(vec2(c*d.x+s*d.y,-s*d.x+c*d.y));
    float R=stock.x,r=1.;
    float inner=(r*q.x<=R*q.y)?r/max(q.y,1.e-12):R*q.x+sqrt(max(0.,r*r-R*R*q.y*q.y));
    vec2 halfSize=vec2(stock.z*(1.+.29*winding.z),stock.w*(1.+.88*winding.z));
    float outer=min(halfSize.x/max(abs(d.x),1.e-10),halfSize.y/max(abs(d.y),1.e-10));
    world=vec3(d*mix(inner,outer,position.y),.045+normal.z*stock.y);
    N=vec3(0,0,1);upperWeight=top?1.:0.;
    innerEdge=position.y*(outer-inner);
    uv=vec2(world.x,top?stock.w+3.14159265*stock.y-world.y:world.y-stock.w);
  }else if(kind==1){
    world.x*=1.+.29*winding.z;world.y+=stock.w*.88*winding.z;
    upperWeight=clamp(.5+.5*(world.z-.045)/stock.y,0.,1.);
  }else if(kind==2){
    float t=1.-chart.y, f=t*t*t*(10.+t*(-15.+6.*t)), angle=mix(winding.x,winding.y,f);
    float c=cos(angle),s=sin(angle);
    float dAngle=(winding.y-winding.x)*30.*t*t*(1.-t)*(1.-t)/max(.00001,3.14159265*stock.y*sin(3.14159265*t));
    N.z-=dAngle*dot(N.xy,vec2(-world.y,world.x));
    mat2 rot=mat2(c,s,-s,c);N.xy=rot*N.xy;world.xy=rot*world.xy;
  }
  if(kind==1 || kind==2){
    float height=1.+.95*winding.z;
    world.z=.045-stock.y+(world.z-.045+stock.y)*height;
    N=normalize(N/vec3(1,1,height));
  }
  if(kind!=0)world.z+=paperLift;""")
desk=edit(desk,"const names='copyRotation","const names='winding leafAlpha copyRotation")
desk=edit(desk,'  if(shadowPass){\n    if(kind==1', '''  if(shadowPass){
    if(kind==1 && upperWeight*(1.-leafAlpha)>fract(52.9829189*fract(dot(floor(gl_FragCoord.xy),vec2(.06711056,.00583715)))))discard;
    if(kind==1''')
desk=edit(desk,'  color=vec4(paper,copyOpacity>0.?copyOpacity:1.);','''  if(kind==1 && leaf>.5){
    float edge=1.-smoothstep(.010,.010+max(fwidth(innerEdge),.001),innerEdge);
    paper=mix(paper,vec3(.51,.49,.43),edge*(1.-leafAlpha)*.8);
    color=vec4(paper,mix(leafAlpha,1.,edge*.65));return;
  }
  color=vec4(paper,kind==1?mix(1.,leafAlpha,upperWeight):1.);''')
desk=edit(desk,'  if(kind==2){\n    float curve=sin', '''  if(kind==2){
    vec2 p=vec2(uv.x*28.,uv.y*7.);
    vec2 d=abs(fract(p+.5)-.5)/max(fwidth(p),vec2(.0001));
    float lines=1.-smoothstep(.20,1.02,min(d.x,d.y));
    paper=mix(paper,vec3(.30,.31,.30),.43*(1.-leafAlpha)*lines);
    float curve=sin''')
desk=edit(desk,'    const shadowKey=[isolated,', '''    const wind=window.wind;
    gl.uniform4fv(U.winding,wind);gl.uniform1f(U.leafAlpha,1.-.79*wind[3]);
    function leafMesh(name){gl.uniform1i(U.kind,1);gl.bindVertexArray(paper.vao);gl.drawArrays(gl.TRIANGLES,...ranges[name]);}
    function solid(){leafMesh('windBottom');drawRims(false);drawRims(true);}
    function veil(){leafMesh('windFold');leafMesh('windTop');}
    const shadowKey=[...wind,isolated,''')
desk=edit(desk,'      drawPaper();\n    }','      solid();veil();\n    }')
desk=edit(desk,'    drawPaper();\n    if(window.paperCopies.length)', '''    solid();gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
    gl.depthMask(false);veil();gl.depthMask(true);gl.disable(gl.BLEND);
    if(window.paperCopies.length)''')
desk=desk[:desk.index('  return async k=>{',desk.index('  function cameraAt(k)'))]+"""
  return k=>{
    let az=(360+.64*(k+1)/60)*radians, blend=ease(k,0,145), split=ease(k,621,669);
    const {a,b}=windAngles(k/60);window.wind=[a,b,blend,ease(k,8,116)];
    const aim=sheetAim.slice();aim[2]+=.30*blend;
    const dist=distance*(1.+.18*split+.035*blend),el=30*radians+2*radians*blend;
    const eye=[aim[0]+dist*Math.cos(el)*Math.sin(az),aim[1]-dist*Math.cos(el)*Math.cos(az),aim[2]+dist*Math.sin(el)];
    window.filmCamera={eye:toWorld(eye),target:toWorld(aim),fov:37};
    window.showPaper=true;window.paperCopies=[];window.exitCut=null;window.paperState=paperState;
    return PortalPaperRender.frame(1920,1080,paperOpts);
  };
})();</script></body></html>"""
desk=desk.replace('<script>window.limitFrame=', '<script>'+ (w/'motion.js').read_text('utf8')+'</script><script>window.limitFrame=')
(w/'desk.html').write_text(desk,'utf8')

def make_field():
    source=(root/'portal_realtime_dynamic_v4.html').read_text('utf8')
    shader=re.search(r'<script id="fragmentShader"[^>]*>([\s\S]*?)</script>',source)[1]
    vertex=re.search(r'<script id="vertexShader"[^>]*>([\s\S]*?)</script>',source)[1]
    def replace_span(start,end,new):
        nonlocal shader
        a=shader.index(start);b=shader.index(end,a)
        shader=shader[:a]+new+'\n'+shader[b:]
    replace_span('vec3 movement(float t)', 'vec3 blend(float s)', (w/'field-motion.glsl').read_text('utf8'))
    replace_span('vec3 center(int i,float t)', 'vec3 tint(int pair)', '''
vec3 center(int i,float t){return i==0?vec3(-3.4,0,-.75):vec3(3.4,0,.75);}
vec3 mouthVel(int i,float t){return vec3(0);}
float angle(int i,float t){return anglesAt(t,i).x;}
float rate(int i,float t){return anglesAt(t,i).y;}
vec3 localPoint(int i,vec3 p,float t){return ry(p-center(i,t),-angle(i,t));}
''')
    shader=edit(shader,'G.wt=vec3(0.,f.x*G.m.y,0.);','G.wt=vec3(0.,anglesAt(z.x,0).y+f.x*G.m.y,0.);')
    shader=edit(shader,'G.wtt=vec3(0.,f.x*G.m.z,0.);','G.wtt=vec3(0.,anglesAt(z.x,0).z+f.x*G.m.z,0.);')
    a=shader.index(' for(int i=0;i<uCounts.x;i++){vec3 c=center(i,0.);')
    b=shader.index(' return best;',a)
    shader=shader[:a]+(w/'markers.glsl').read_text('utf8')+shader[b:]
    shader=edit(shader,'float vmax=i%2==0?0.:(i<6?uMotion.x*(R()+aa()+.15):uMotion.y*uMotion.z);','float vmax=uMotion.x*(R()+aa()+.68);')
    shader=edit(shader,'tint(frameId/2)*(frameId%2==1?1.6:.8)','(frameId==0?vec3(.94,.51,.052):vec3(.055,.58,.80))')
    field='<script id="vert" type="text/plain">'+vertex+'</script><script id="frag" type="text/plain">'+shader+'</script><script>'+(w/'field.js').read_text('utf8')+'</script>'
    (w/'field.html').write_text('<!doctype html><meta charset=utf-8>'+field,'utf8')
make_field()
page='<!doctype html><meta charset=utf-8><iframe src="desk.html" id="desk"></iframe><iframe src="field.html" id="field"></iframe><script>'+(w/'composite.js').read_text('utf8')+'</script>'
(w/'scene.html').write_text(page,'utf8')
runner=(prev/'render.cjs').read_text('utf8')
runner=runner.replace("'--disable-accelerated-2d-canvas'", "'--allow-file-access-from-files','--disable-accelerated-2d-canvas'")
runner=runner.replace("typeof limitFrame==='function' && !!window.PortalPaperRender","window.readyToRender===true")
runner=runner.replace('length:265','length:1562').replace("'limitFrame('+(1458+i)+')'","'shotFrame('+i+')'")
runner=runner.replace("throw Error('Desk renderer unavailable')","throw Error('Renderer unavailable '+await ev('window.failReason'))")
(w/'render.cjs').write_text(runner,'utf8')
clips=[(66309,66930,'第五节_嵌入纸面与双孔同步翻转'),(66930,67194,'第五节_双门翻转与嵌入分屏'),(67194,67871,'第五节_双门异速与孔道累计缠绕')]
enc=(prev/'encode.py').read_text('utf8').replace('range(265)','range(1562)')
enc=re.sub(r'^clips = .*$', 'clips = '+repr([(a-66309,b-a,n) for a,b,n in clips]),enc,flags=re.M)
(w/'encode.py').write_text(enc,'utf8')
jsx=(prev/'install.jsx').read_text('utf8')
jsx=re.sub(r'var edits=\[.*?\];','var edits='+json.dumps([[a,b,n+'.mp4'] for a,b,n in clips],ensure_ascii=False)+';',jsx)
for a,b in [(prev.name,w.name),('第五节_待定的度规函数_同行问号','第五节_二维门嵌入面重现与桌前绕转'),('a===65805&&b===66044','a===66044&&b===66309'),('a<66309&&b>66044','a<67871&&b>66309'),('pos/T>=66044&&pos/T<66309?pos:String(66044*T)','pos/T>=66309&&pos/T<67871?pos:String(66309*T)')]:
    jsx=edit(jsx,a,b)
(w/'install.jsx').write_text(jsx,'utf8')
proof=(prev/'proof.jsx').read_text('utf8').replace(prev.name,w.name).replace('66044+','66309+')
(w/'proof.jsx').write_text(re.sub(r'frames=\[.*?\]', 'frames=[-1,0,180,647,839,1038,1341,1561]',proof),'utf8')
