from pathlib import Path
d=Path('tmp/desk-construction'); prev=Path('tmp/desk-hypercube'); h=(prev/'desk.html').read_text(encoding='utf8')
def sub(a,b):
 global h
 assert h.count(a)==1,a
 h=h.replace(a,b)
a=h.index('function crossingHalf(');b=h.index('function geometry(params)',a)
h=h[:a]+h[b:]
a=h.index('  const half=crossingHalf(');b=h.index('root.PortalPaperFilm=',a)
h=h[:a]+'''  // In the developed cylindrical strip sigma is transverse arc length.
  // A constant axial slope continues straight through both tangent planes.
  const radius=h,bend=Math.PI*h,lead=1.12,slope=.64,metric=Math.hypot(1,slope);
  function path(sigma){
    const theta=Math.min(Math.PI,Math.max(0,sigma/radius));
    const y=sigma<0?-1+sigma:sigma>bend?-1-(sigma-bend):-1+radius*Math.sin(theta);
    return {p:[(sigma-bend/2)*slope,y,radius*Math.cos(theta)],
      n:[0,Math.sin(theta),Math.cos(theta)],dist:(sigma+lead)*metric};
  }
  return {R,h,X,Y,perimeter,rim,path,bend,lead,slope,total:(2*lead+bend)*metric};
}
const duration=54;
'''+h[b:]
sub('root.PortalPaperFilm={duration,geometry,animation,cameraTrack};','root.PortalPaperFilm={duration,geometry};')
sub('const inkRadius=.00712;', 'const inkRadius=.025;')
sub('uniform float fold;\nout vec3 world', 'uniform float fold;\nuniform bool upperPart;\nout vec3 world')
sub('  if(kind==3)world+=.0012*N;', '''  if(kind==2 || kind==3){
    if(upperPart){
      float a=3.14159265*fold,ca=cos(a),sa=sin(a),halfA=.5*a;
      float sinc=halfA<.0001 ? 1.-halfA*halfA/6. : sin(halfA)/halfA;
      vec2 hinge=vec2(stock.w,-stock.y)+3.14159265*stock.y*sinc*vec2(cos(halfA),sin(halfA));
      mat2 basis=mat2(-ca,-sa,sa,-ca);
      world.yz=hinge+basis*(position.yz-vec2(stock.w,stock.y));
      N.yz=basis*normal.yz;
    }
    world.z+=.045;
    if(kind==3)world+=.0012*N*sign(dot(N,eye-world));
  }''')
sub('void main(){\n  if(shadowPass){\n    if(kind==1', '''vec2 sheetChart(){
  return vec2(uv.x,leaf>0.?stock.w+3.14159265*stock.y-uv.y:stock.w+uv.y);
}
void main(){
  if(shadowPass){
    if(kind==1''')
sub('stadium(world.xy,stock.x*build.x)','stadium(sheetChart(),stock.x*build.x)')
sub('stadium(world.xy,R*cut)','stadium(sheetChart(),R*cut)')
sub('if(distanceToEdge>=aa || dot(N,eye-world)<=0.)discard;', 'if(distanceToEdge>=aa)discard;')
sub('vec3(.71,.130,.101)','vec3(.86,.065,.048)')
a=h.index("  range('rim',()=>{"); b=h.index('  return {data:new Float32Array(data),ranges};',a)
h=h[:a]+'''  for(const upper of [true,false]){
    range(upper?'upperRim':'lowerRim',()=>{
      const breaks=[0,R,R+Math.PI,3*R+Math.PI,3*R+2*Math.PI,g.perimeter].map(x=>x/g.perimeter);
      for(let i=0;i<5;i++)quads(i%2===1?80:2,28,(u,v)=>{
        const turn=C.mix(breaks[i],breaks[i+1],u),theta=(v+(upper?0:1))*Math.PI/2;
        const sn=Math.sin(theta),cs=Math.cos(theta),{p,n}=g.rim(turn,1-h*sn);
        return [p[0],p[1],h*cs,-n[0]*sn,-n[1]*sn,cs,turn,theta/Math.PI];
      });
    });
    range(upper?'upperInk':'lowerInk',()=>{
      const pad=inkRadius*2.5;
      function strip(lo,hi,count){
        quads(count,1,(u,v)=>{
          const sigma=C.mix(lo,hi,u),row=g.path(sigma);
          const tangent=C.unit([g.slope,row.n[2],-row.n[1]]);
          const width=(2*v-1)*pad,lateral=cross(row.n,tangent);
          return [...C.add(row.p,C.mul(lateral,width)),...row.n,row.dist,width];
        });
      }
      if(upper){strip(-g.lead-pad,0,4);strip(0,g.bend/2,48);}
      else{strip(g.bend/2,g.bend,48);strip(g.bend,g.bend+g.lead+pad,4);}
    });
  }
'''+h[b:]
sub("castState exitClip'.split","castState exitClip upperPart'.split")
sub('ratio=16/9;track=F.cameraTrack(g,ratio);desk=', 'ratio=16/9;desk=')
sub('if(ratio!==aspect){track=F.cameraTrack(g,aspect);ratio=aspect;}','')
a=h.index('    const s=F.animation(g,0),cam=');b=h.index('    const forward=',a)
h=h[:a]+'''    const s=window.paperState||{fold:0,cut:0,arc:0,sweep:0,guide:0,ink:0};
    const cam=window.filmCamera||{eye:[-10,-9,11],target:[0,2.9,0],fov:37};
'''+h[b:]
sub('gl.uniform1f(U.ink,s.ink);','gl.uniform1f(U.ink,s.ink*g.total);')
sub('if(s.arc>0){gl.uniform1i(U.kind,2);gl.drawArrays(gl.TRIANGLES,...ranges.rim);}', '''if(s.arc>0){gl.uniform1i(U.kind,2);
        gl.uniform1i(U.upperPart,1);gl.drawArrays(gl.TRIANGLES,...ranges.upperRim);
        gl.uniform1i(U.upperPart,0);gl.drawArrays(gl.TRIANGLES,...ranges.lowerRim);}''')
sub('gl.uniform1i(U.kind,3);gl.drawArrays(gl.TRIANGLES,...ranges.ink);','''gl.uniform1i(U.kind,3);
      gl.uniform1i(U.upperPart,1);gl.drawArrays(gl.TRIANGLES,...ranges.upperInk);
      gl.uniform1i(U.upperPart,0);gl.drawArrays(gl.TRIANGLES,...ranges.lowerInk);''')
sub('if(!shadowBuilt){gl.bindFramebuffer', '''const shadowKey=[s.fold,s.cut,s.arc,s.sweep,!!window.showPaper].join('/');
    if(shadowBuilt!==shadowKey){gl.bindFramebuffer''')
sub('shadowBuilt=true;}','shadowBuilt=shadowKey;}')
(d/'desk.html').write_text(h,encoding='utf8')
r=(prev/'render.cjs').read_text(encoding='utf8')
a=r.index('const frames=');b=r.index('const end=',a)
r=r[:a]+'''const frames=check?[0,110,221,295,360,460,577,650,745,838,900,979,1040,1123]:Array.from({length:1124},(_,k)=>k);
'''+r[b:]
(d/'render.cjs').write_text(r,encoding='utf8')
