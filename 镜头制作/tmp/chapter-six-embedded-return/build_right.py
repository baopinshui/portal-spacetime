import os, re, json
from pathlib import Path
w=Path(__file__).resolve().parent
c=Path(os.environ['TEMP'])/'portal-ch6-embedded-return'
def edit(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
s=(w.parent/'chapter-five-winding-motion/desk.html').read_text('utf8')
s=s.replace('.88*winding.z',f'{(4.05*1.29*6.48/5.76/2.32-1):.10f}*winding.z')
s=edit(s,"const names='winding leafAlpha", "const names='openPaper winding leafAlpha")
s=edit(s,'uniform vec4 winding;uniform float leafAlpha;', 'uniform vec4 winding;uniform float leafAlpha,openPaper;')
s=edit(s,'gl.uniform4fv(U.winding,wind);','gl.uniform1f(U.openPaper,window.opening);gl.uniform4fv(U.winding,wind);')
s=edit(s,'  const shadowKey=[...wind,isolated,','  const shadowKey=[window.opening,...wind,isolated,')
s=edit(s,'    float outer=min(halfSize.x','    inner*=mix(.004,1.,openPaper);\n    float outer=min(halfSize.x')
s=edit(s,'N.xy=rot*N.xy;world.xy=rot*world.xy;', 'N.xy=rot*N.xy;world.xy=rot*world.xy*mix(.004,1.,openPaper);')
s=edit(s,'    world=pivot+1.8*(world-pivot);','''    world=pivot+1.8*(world-pivot);
    float theta=atan(-1.13,.08),ca=cos(theta-.026),sa=sin(theta-.026),sc=max(1.,stock.z/3.6);
    vec2 home=vec2(0.,stock.w+1.57079632679*stock.y)+sc*mat2(cos(theta),sin(theta),-sin(theta),cos(theta))*vec2(.65,1.);
    world.xy=home+sc*5.76/(2.*stock.z*1.29)*mat2(ca,sa,-sa,ca)*unscaledPaper.xy;
    world.z=-stock.y-.032+sc*.056+.90*openPaper*(unscaledPaper.z-(paperLift+.045-stock.y));
    N.xy=mat2(ca,sa,-sa,ca)*N.xy;
    N=normalize(vec3(N.xy,N.z*(sc*5.76/(2.*stock.z*1.29))/.90));''')
s=edit(s,'right=C.unit(cross(forward,[0,0,1])),up=cross(right,forward);','right=C.unit(cross(forward,cam.up||[0,0,1])),up=cross(right,forward);')
s=edit(s,"const names='openPaper winding", "const names='inkAnchor inkBasis inkOpacityCamera cameraArc[0] openPaper winding")
s=edit(s,'out vec3 world,N,unscaledPaper;', 'uniform float cameraArc[65];out float inkMeridian;out vec3 world,N,unscaledPaper;')
s=edit(s,'  upperWeight=0.;innerEdge=1.;uv=chart;', '''  inkMeridian=0.;
  if(kind==2){
    float station=64.*chart.y;int j=int(station);
    inkMeridian=-mix(cameraArc[j],cameraArc[min(j+1,64)],fract(station));
  }
  upperWeight=0.;innerEdge=1.;uv=chart;''')
s=edit(s,'vec2 sheetChart(){',(w/'camera-ink.glsl').read_text('utf8')+'\nvec2 sheetChart(){')
s=edit(s,'color=vec4(paper,mix(leafAlpha,1.,edge*.65));','color=cameraOnPaper(paper,mix(leafAlpha,1.,edge*.65),shade);')
s=edit(s,'color=vec4(paper,kind==1?mix(1.,leafAlpha,upperWeight):1.);','color=cameraOnPaper(paper,kind==1?mix(1.,leafAlpha,upperWeight):1.,shade);')
s=edit(s,'gl.uniform1f(U.openPaper,window.opening);','''const stamp=window.paperCameraInk;
    gl.uniform4fv(U.inkAnchor,stamp.anchor);gl.uniform4fv(U.inkBasis,stamp.basis);
    gl.uniform1f(U.inkOpacityCamera,stamp.opacity);gl.uniform1fv(U['cameraArc[0]'],stamp.arc);
    gl.uniform1f(U.openPaper,window.opening);''')
(c/'desk.html').write_text(s,'utf8')
r=(w.parent/'chapter-six-paper-question/desk.cjs').read_text('utf8')
r=r.replace('!!window.portalEmbedding?.getStatus().total','!!window.PortalPaperRender')
r=r.replace('portal-ch6-paper-question',c.name).replace("path.resolve(dir,'../chapter-six-axis-flight/desk.html')","path.join(cache,'desk.html')")
i=r.index("await ev(fs.readFileSync(path.join(dir,'shot.js')")
j=r.index('const scout=',i)
r=r[:i]+"""await ev(fs.readFileSync(path.join(dir,'right.js'),'utf8')+';void prepareReturn('+JSON.stringify(JSON.parse(fs.readFileSync(path.join(cache,'route.json'))).frames)+')');
"""+r[j:]
a=r.index('const frames=scout?');b=r.index('for(const k of frames)',a)
r=r[:a]+"""const frames=scout?[0,25,52,75,100,134,193,320,422,505,581,669]:Array.from({length:670},(_,i)=>i);
"""+r[b:]
a=r.index("fs.writeFileSync(f,Buffer.from(await ev(");b=r.index('if(k%120',a)
r=r[:a]+"""const p=await ev('returnFrame('+k+')');
fs.writeFileSync(f,Buffer.from(p.jpg,'base64'));fs.writeFileSync(f+'.json',JSON.stringify({warp:p.warp,where:p.where}));"""+r[b:]
(w/'desk.cjs').write_text(r,'utf8')
