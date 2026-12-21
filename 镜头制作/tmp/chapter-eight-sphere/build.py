from pathlib import Path
import base64,room,mathart
d=Path(__file__).resolve().parent
prev=d.parent/'chapter-eight-metric'
mathart.prepare(prev,d)
def read(f):return (d/f).read_text('utf8')
s=(prev/'desk.html').read_text('utf8')
s=s[:s.index('<script>\n(async()=>{\n  const m=new Image();')]
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:95],s.count(a))
    s=s.replace(a,b)
def before(a,b):rep(a,b+'\n'+a)
before('  function blocks(poses){',read('mesh.js'))
before('    if(window.diagramSheet){', """    window.gridStart=-1;
    if(window.sphereState?.s>0){
       paperSurface(window.sphereState);
       illustrate(window.sphereState);
    }""")
before('uniform vec2 cageState;uniform int sliceMode;',read('ink.glsl'))
before('    if(material==5){color=focusOnly?',"""    if(material==19){color=tangentSheet(uv);return;}
    if(material>=16){
       vec3 N1=normalize(N);
       float l=.78+.18*dot(N1,normalize(vec3(.32,-.68,.85)))+.07*dot(N1,normalize(eye-world));
       color=vec4(surface.rgb*l+.038+.042*pow(max(dot(N1,normalize(eye-world)),0.),4.),visibility.x*(material==17?visibility.y:1.));
       return;
    }""")
rep('    if(material==13){albedo*=.993','''    if(material==14&&!gl_FrontFacing)n=-n;
    if(material==13||material==14||material==15){albedo*=.993''')
rep('    if(material==13 && n.z>.98 && hasText){', '''    if(material==14){
       vec3 lift=normalize(eye-world);
       vec3 studioKey=normalize(lift+.79*normalize(vec3(-1.,1.,1.7)));
       float skylight=max(dot(n,studioKey),0.);
       float reflectMat=max(-n.z,0.);
       vec3 bounce=vec3(.02,.104,.092)*reflectMat;
       vec3 card=albedo*(vec3(.475,.50,.54)+skylight*vec3(.65,.61,.52))+bounce;
       deskColor=mix(deskColor,card,.85*bent);
       if(progress.x>0.)deskColor=traceTriangle(deskColor,n);
       if(fieldData.y>0.&&fieldData.z>0.)deskColor=fieldOnPaper(deskColor,n);
    }
    if(((material==13 && n.z>.98)||material==14) && hasText){''')
rep("  const names='signatureInk inkOpacity","  const names='octant progress slide bent fieldData visibility signatureInk inkOpacity")
rep('  gl_Position=vec4(dot(d,right)*lens.x,dot(d,up)*lens.y,lens.z*z+lens.w,z);','  gl_Position=vec4(dot(d,right)*lens.x,dot(d,up)*lens.y+slide*z,lens.z*z+lens.w,z);')
before('uniform mat4 lightMatrix;','uniform float slide;')
before('    const blocks=desk.blocks(window.blockState||[]), count=blocks.length/12;',"""    const shape=window.sphereState;
    if(shape){
      gl.uniform1f(U.slide,shape.slide);
      gl.uniform1f(U.bent,shape.s);
      gl.uniform4f(U.fieldData,shape.change,shape.field,shape.fieldAlpha,shape.near);
      gl.uniform2f(U.visibility,shape.vis,shape.echo);
      gl.uniformMatrix3fv(U.octant,false,shape.axes);
      gl.uniform4f(U.progress,shape.ink,shape.q,shape.plane,shape.guide);
    }""")
rep('gl.drawArrays(gl.TRIANGLES,0,count);}', 'gl.drawArrays(gl.TRIANGLES,0,window.gridStart>=0?window.gridStart:count);}')
rep('const shadowKey=[JSON.stringify(window.blockState)', 'const shadowKey=[shape?.k,JSON.stringify(window.blockState)')
rep('gl.drawArrays(gl.TRIANGLES,0,desk.count);drawBlocks();','''gl.drawArrays(gl.TRIANGLES,0,desk.count);
    gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
    drawBlocks();gl.disable(gl.BLEND);''')
rep("    if(window.chPass!=='bare')drawPaper();","""    if(window.chPass!=='bare')drawPaper();
    if(window.gridStart>=0 && count>window.gridStart){
      gl.bindVertexArray(window.blockGPU.vao);
      gl.uniform1i(U.kind,0);
      gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(false);
      gl.drawArrays(gl.TRIANGLES,window.gridStart,count-window.gridStart);
      gl.depthMask(true);gl.disable(gl.BLEND);
    }""")
rep('float inkAmount=texture(metricText,vec2(uv.x,1.-uv.y)).r;', '''vec2 offset=(uv-.5)*mix(vec2(1.),vec2(1.17,1.4),bent);
       vec2 st=vec2(offset.x,-offset.y);
       float inkAmount=(material==13?texture(metricText,.5+st).r:metricEquation(st,fieldData.x))*(1.-smoothstep(.42,.94,fieldData.w));''')
def sub(src,a,b):
    assert src.count(a)==1,a
    return src.replace(a,b)
s=room.interior(s,d,sub)
s+='<script>\n'+read('transport.js')+'\n'+read('scene.js').replace('FLAT_IMAGE',base64.b64encode((prev/'metric.png').read_bytes()).decode()).replace('METRIC_IMAGE',base64.b64encode((d/'print.png').read_bytes()).decode())+'\n</script></body></html>'
(d/'sphere.html').write_text(s,'utf8')
