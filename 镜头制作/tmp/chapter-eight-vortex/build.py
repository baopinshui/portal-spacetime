from pathlib import Path
import re
d=Path(__file__).resolve().parent
prev=d.parent/'chapter-eight-sphere'
s=(prev/'sphere.html').read_text('utf8')
title=(prev.parent/'chapter-eight-holonomy/shot.html').read_text('utf8')
def rep(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a[:66])
    s=s.replace(a,b)
def splice(a,b,q):
    global s
    i=s.index(a)
    j=s.index(b,i+len(a))
    s=s[:i]+q+s[j:]
def text(p):return (d/p).read_text('utf8')
# Same folding chair as the wide-angle room at the chapter heading.
chair=title[title.index('  function chair(){'):title.index('  slab(.65,1,.030,1288/138')]
splice('  slab(0,-8.0,-3.4','  const casterStart=data.length/12;',chair+'  chair();\n')
rep('  // The workstation\'s +y is radial. The chair is behind this close view.','  // The workstation\'s +y is radial.')
rep('  function blocks(poses){',text('rings.js')+'''

  function blocks(poses){''')
rep('    if(material>=20){','''    if(material==24){
       float front=abs(dot(normalize(N),normalize(eye-world)));
       vec3 pigment=mix(vec3(.39,.012,.01),vec3(1.,.112,.11),smoothstep(.0,.5,front));
       color=vec4(pigment+vec3(.012,.122,.09)*pow(front,5.),1.);
       return;
    }
    if(material>=20){''')
rep('uniform float roomTime;', 'uniform float roomTime,roomMix;')
rep('return .78*c;', 'return mix(.78,id==21?1.:.95,roomMix)*c;')
rep('else if(id==21)c=column(Hit(wp,d),a,fw);','''else if(id==21){
     float b=radians(157.5)-atan(-1.13,.08);
     vec2 rd=mat2(cos(b),sin(b),-sin(b),cos(b))*d.xy;
     c=column(Hit(wp,vec3(rd,d.z)),a,fw);
 }''')
rep("const names='letters roomTime octant","const names='letters roomTime roomMix octant")
rep('gl.uniform1f(U.roomTime,47.91+shape.k/60);','gl.uniform1f(U.roomTime,47.91+shape.k/60);gl.uniform1f(U.roomMix,shape.light);')
rep('const shadowKey=[shape?.k,','const shadowKey=[shape?.key,')
rep('    const blocks=desk.blocks(window.blockState||[]), count=blocks.length/12;\n','')
rep('    gl.bindBuffer(gl.ARRAY_BUFFER,window.blockGPU.buffer);gl.bufferData(gl.ARRAY_BUFFER,blocks,gl.DYNAMIC_DRAW);','''    if(window.lastGeometry!==shape.cache){
       const blocks=desk.blocks([]);
       gl.bindBuffer(gl.ARRAY_BUFFER,window.blockGPU.buffer);gl.bufferData(gl.ARRAY_BUFFER,blocks,gl.DYNAMIC_DRAW);
       window.lastGeometry=shape.cache;window.lastCount=blocks.length/12;
    }
    const count=window.lastCount;''')
rep('gl.drawArrays(gl.TRIANGLES,...desk.casters);drawBlocks();','''gl.drawArrays(gl.TRIANGLES,...desk.casters);
      if(shape.key<72)drawBlocks();
      else {gl.bindVertexArray(window.blockGPU.vao);gl.drawArrays(gl.TRIANGLES,0,window.shadowLimit);}''')
splice('<script data-source="embedding/render.js">','<script>'+chr(10)+'// Right-handed local coordinates','')
rep('    return new Float32Array(data);'+chr(10)+'  }'+chr(10)+'  return {blocks,','''    window.shadowLimit=data.length/12;
    arrows(window.sphereState);
    return new Float32Array(data);
  }
  return {blocks,''')
view=re.search(r'const finalView=(\[.*?\]);',title)[1]
s=s[:s.index(' window.sphereFilm=')]+text('look.js').replace('TITLE_VIEW',view)+'\n</script></body></html>'
(d/'vortex.html').write_text(s,'utf8')
