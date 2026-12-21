from pathlib import Path
src=Path('tmp/cone-cutout');d=Path('tmp/cone-readability')
def read(n):return (src/n).read_text('utf-8-sig')
def write(n,s):(d/n).write_text(s,'utf8')
write('desk.js',read('desk.js'))
s=read('desk.html').replace('uniform bool samplePass,cutSample;','uniform bool samplePass,cutSample;uniform int upperLayer;uniform float coneVeil;')
s=s.replace('  bool upper=unscaledPaper.z>paperLift+.045;', '''  bool upper=unscaledPaper.z>paperLift+.045;
  if(!shadowPass && upperLayer>=0 && (kind==1||kind==2)){
    // Draw the inner wall, the outer branch, the paper, and the freed piece separately.
    int layer=samplePass?3:kind==1?2:sin(3.14159265*uv.y)>.6?0:1;
    if(layer!=upperLayer)discard;
  }''')
s=s.replace('  color=vec4(paper,mix(surfaceAlpha,1.,letterCoverage));','''  if(kind==2 && !upper){
    vec2 turns=vec2(uv.x*(4.*stock.x+6.2831853)*3.0,uv.y*13.);
    vec2 df=abs(fract(turns+.5)-.5)/max(fwidth(turns),vec2(.0001));
    paper=mix(paper,vec3(.22,.28,.32),coneVeil*.22*(1.-smoothstep(.15,1.15,min(df.x,df.y))));
  }
  color=vec4(paper,mix(surfaceAlpha,1.,letterCoverage));''')
s=s.replace("const names='samplePass", "const names='upperLayer coneVeil samplePass")
s=s.replace('gl.uniform1i(U.samplePass,0);gl.uniform1i(U.cutSample','gl.uniform1i(U.upperLayer,-1);gl.uniform1f(U.coneVeil,window.coneVeil||0);gl.uniform1i(U.samplePass,0);gl.uniform1i(U.cutSample')
s=s.replace('for(const side of [1,0]){','''const passes=window.coneVeil>0?[[1,-1],[0,0],[0,1],[0,2],[0,3]]:[[1,-1],[0,-1]];
      for(const [side,layer] of passes){
        gl.uniform1i(U.upperLayer,layer);''')
s=s.replace('gl.uniform1i(U.sheetPass,-1);gl.depthFunc(gl.LESS);','gl.uniform1i(U.upperLayer,-1);gl.uniform1i(U.sheetPass,-1);gl.depthFunc(gl.LESS);')
write('desk.html',s)
s=read('patch.js')
s=s.replace('if(other)v3[1]*=-1;', 'if(other){v3[1]*=-1;return world(tip.map((x,i)=>x+v3[i]));}')
s=s.replace('    const secondOpacity=0;\n    if(secondOpacity>0)drawSheet(true);\n    const secondary=verts.length/9;','')
i=s.index('    const mainEnd=');j=s.index('    const cp=',i)
s=s[:i]+'''    const mainEnd=verts.length/9;
    // The continuation on the opposite flank stays on the parent when the sample lifts.
    const reverseFade=1-smooth(n,130,160);
    if(reverseFade>0){
      for(const impact of [-.041,.041]){
        const tail=path(impact,1,true).filter(q=>Math.abs(q[1])>=half && q[2]<=draw*.52)
          .map(q=>surface(q[0],Math.sign(q[1])*(2*half-Math.abs(q[1])),true));
        if(tail.length>1){addLine(tail,7,[.37,.25,.18],.0006);addLine(tail,3.5,[1.,.78,.34],.0008);}
      }
    }
    const tailEnd=verts.length/9;
    // A dashed continuation distinguishes the part lying behind the translucent near face.
    for(const impact of [-.041,.041]){
      const ray=path(impact,e,false);
      let run=[];
      for(const q of ray){
        if(q[2]<draw*.52 && Math.floor(q[2]/.010)%2===0){run.push(surface(q[0],q[1]));continue;}
        if(run.length>1){addLine(run,7,[.36,.23,.16],.0010);addLine(run,3.5,[1.,.80,.40],.0011);}run=[];
      }
      if(run.length>1){addLine(run,7,[.36,.23,.16],.0010);addLine(run,3.5,[1.,.80,.40],.0011);}
    }
    const dashEnd=verts.length/9;
'''+s[j:]
i=s.index('    function paint(both)');j=s.index('    ctx.restore();',i)
s=s[:i]+'''    // Colour and light paths are composited separately so a translucent surface
    // retains opaque, legible ink. The depth prepass determines which runs are hidden.
    const painted=smooth(n,170,179);
    gl.depthFunc(gl.LEQUAL);
    gl.drawArrays(gl.TRIANGLES,0,fillEnd);
    ctx.globalAlpha=alpha*painted*(.35+.25*unroll);ctx.drawImage(glc,0,0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.depthMask(false);
    gl.drawArrays(gl.TRIANGLES,fillEnd,mainEnd-fillEnd);
    gl.depthFunc(gl.GREATER);gl.drawArrays(gl.TRIANGLES,tailEnd,dashEnd-tailEnd);
    gl.depthFunc(gl.LEQUAL);gl.drawArrays(gl.TRIANGLES,dashEnd,verts.length/9-dashEnd);
    ctx.globalAlpha=alpha;ctx.drawImage(glc,0,0);
    if(reverseFade>0 && tailEnd>mainEnd){
      gl.clear(gl.COLOR_BUFFER_BIT);gl.depthFunc(gl.ALWAYS);
      gl.drawArrays(gl.TRIANGLES,mainEnd,tailEnd-mainEnd);
      ctx.globalAlpha=alpha*.74*reverseFade;ctx.drawImage(glc,0,0);
    }
    gl.depthMask(true);gl.depthFunc(gl.LEQUAL);
'''+s[j:]
write('patch.js',s)
s=read('orbit.js').replace('frames=742','frames=1112')
s=s.replace('  window.orbitFrame=function(n){','''  // Monotone cubic interpolation of shot time. Neighbouring phase velocities
  // meet at each knot so camera and geodesic motion remain continuous.
  const knots=[[0,0],[60,60],[169,119],[266,176],[352,235],[400,252],[530,344],[693,455],[1112,742]];
  const slope=(i)=>(knots[i+1][1]-knots[i][1])/(knots[i+1][0]-knots[i][0]);
  const tangent=i=>i===0?slope(0):i===knots.length-1?slope(i-1):2/(1/slope(i-1)+1/slope(i));
  function sourceTime(frame){
    let i=0;while(frame>knots[i+1][0])i++;
    const [x,y]=knots[i],[x1,y1]=knots[i+1],dx=x1-x,t=(frame-x)/dx,u=1-t;
    return u*u*(1+2*t)*y+t*t*(3-2*t)*y1+dx*t*u*(u*tangent(i)-t*tangent(i+1));
  }
  window.orbitFrame=function(frame){
    const n=sourceTime(frame);''').replace('ease((b-40)/53)','ease((b-35)/45)')
s=s.replace('const veil=ease((b-29)/60);','const coneVeil=ease((n-44)/44)*(1-ease((b-23)/55));\n    desk.coneVeil=coneVeil;\n    const veil=Math.max(coneVeil,ease((b-29)/60));')
s=s.replace('mix(1,.21,veil)','mix(1,mix(.21,.23,coneVeil),veil)').replace('if(b>=92)','if(b>=80)').replace('b-92','b-80').replace('ease((b-203)/62)','ease((b-165)/65)')
s=s.replace('const time=clock0+(541+n)/60','const time=clock0+(541+frame)/60').replace('window.frameDiagnostics={n,','window.frameDiagnostics={frame,n,')
write('orbit.js',s)
s=read('render.cjs');i=s.index('frames=check?');j=s.index(':Array.from',i)
s=s[:i]+"frames=check?[0,55,123,165,207,235,266,311,352,397,430,481,549,627,704,876,1109]"+s[j:]
s=s.replace("if(process.argv.includes('--camera') && (i<67 || i>=341))continue;if(!check && !process.argv.includes('--camera') && fs.existsSync(fname))continue;","if(!check&&fs.existsSync(fname))continue;")
write('render.cjs',s)
write('review.py',read('review.py').replace('cone-cutout','cone-readability'))
