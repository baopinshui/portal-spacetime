from pathlib import Path
src=Path('tmp/cone-dolly');d=Path('tmp/cone-cutout')
def read(n):return (src/n).read_text('utf-8-sig')
def write(n,s):(d/n).write_text(s,'utf8')
for n in ['desk.js','review.py','verify.py','join.py','proof.jsx','relink.jsx','render.cjs']:
 write(n,read(n).replace('cone-dolly','cone-cutout').replace('_连续俯拍.mp4','_局部取下展开.mp4'))
s=read('desk.html')
s=s.replace('uniform float pageFlip,deskDrop;','uniform float pageFlip,deskDrop;uniform vec3 sampleTravel;uniform bool samplePass;')
s=s.replace('world.z-=deskDrop;','world.z-=deskDrop;if(kind==2 && samplePass)world+=sampleTravel;')
s=s.replace('uniform float throatWidth,nearCut;','uniform float throatWidth,nearCut;uniform bool samplePass,cutSample;')
s=s.replace('  bool upper=unscaledPaper.z', '''  // The cutting curve is expressed in material coordinates, before any motion.
  if(kind==2 && cutSample){
    float meridian=.6*stock.y*(1.570796326795-3.14159265359*uv.y+acos(.6));
    float run=uv.x*(4.*stock.x+6.28318530718);
    float join=3.*stock.x+3.14159265359;
    bool face=run>=stock.x+3.14159265359 && run<=join;
    bool cap=run>=join && run<=join+1.570796326795;
    float axial=.6*max(join-run,0.);
    bool piece=(face||cap) && length(vec2(axial,meridian))<=.215;
    if(piece!=samplePass)discard;
  }
  bool upper=unscaledPaper.z''')
s=s.replace("const names='deskDrop", "const names='samplePass sampleTravel cutSample deskDrop")
s=s.replace('gl.uniform1f(U.deskDrop,','gl.uniform1i(U.samplePass,0);gl.uniform1i(U.cutSample,!!window.cutSample);gl.uniform3fv(U.sampleTravel,window.sampleTravel||[0,0,0]);gl.uniform1f(U.deskDrop,')
s=s.replace('shadowKey=[next,','shadowKey=[next,window.cutSample,window.nativeSample,window.sampleTravel,')
s=s.replace('      drawRims(true);\n    }','''      drawRims(true);
      if(window.cutSample && window.nativeSample){
        gl.uniform1i(U.samplePass,1);drawRims(false);drawRims(true);gl.uniform1i(U.samplePass,0);
      }
    }''')
write('desk.html',s)
s=read('patch.js')
s=s.replace('const isolate=.72*smooth(n,76,112)+.28*smooth(n,140,162),alpha=smooth(n,66,94),limit=smooth(n,131,152),unroll=smooth(n,152,225);','const alpha=smooth(n,76,104),limit=smooth(n,179,197),unroll=smooth(n,193,235);')
s=s.replace('const endView=smooth(n,145,222),e=1-limit;', 'const e=1-limit;')
s=s.replace('const lift=smooth(n,111,183);','const lift=smooth(n,129,173);')
s=s.replace('tip[0]+flat[0],tip[1]+flat[1],tip[2]+.34*lift+flat[2]','tip[0]-.46*lift+flat[0],tip[1]-.22*lift+flat[1],tip[2]+.30*lift+flat[2]')
s=s.replace('const secondOpacity=1-smooth(n,137,160);','const secondOpacity=0;')
s=s.replace('const draw=smooth(n,95,163);','const draw=smooth(n,89,137);')
s=s.replace('    addLine(angles.map(g=>surface(R0,g,other)),3.8,other?[.56,.64,.63]:[.49,.41,.32],.00035);','')
s=s.replace('    drawSheet(false);','    drawSheet(false);\n    const fillEnd=verts.length/9;\n    addLine(angles.map(g=>surface(R0,g)),2.8,[.42,.34,.23],.00035);')
s=s.replace('    if(n>=162)', '    if(false)')
# Blend the in-place change of shading on the detached mesh. During lift the actual
# cut faces receive the desk lighting. The same parameterised points carry the ink.
i=s.index('    if(false)');j=s.index('    ctx.restore();',i)
s=s[:i]+'''    const painted=smooth(n,170,179);
    paint(false);ctx.globalAlpha=painted*alpha;ctx.drawImage(glc,0,0);
    if(painted<1){
      gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.depthFunc(gl.LEQUAL);
      gl.colorMask(false,false,false,false);gl.drawArrays(gl.TRIANGLES,0,fillEnd);gl.colorMask(true,true,true,true);
      gl.drawArrays(gl.TRIANGLES,fillEnd,mainEnd-fillEnd);
      gl.drawArrays(gl.TRIANGLES,dashEnd,verts.length/9-dashEnd);
      ctx.globalAlpha=alpha*(1-painted);ctx.drawImage(glc,0,0);
    }
'''+s[j:]
write('patch.js',s)
s=read('orbit.js').replace('225-159*ease(Math.max(b,0)/82)','245-179*ease(Math.max(b,0)/85)').replace('const lift=ease((coneTime-111)/72);','const lift=ease((coneTime-129)/44);').replace('mix(-R,0,settle),0,mix(tip[2]+.34*lift,0,settle)','mix(-R-.39*lift,0,settle),-.17*lift,mix(tip[2]+.25*lift,0,settle)')
s=s.replace('desk.pageFlip=pi;', '''desk.cutSample=lift>0;
    desk.nativeSample=coneTime<179;
    desk.sampleTravel=[.46*scale*lift,-.22*scale*lift,.30*scale*lift];
    desk.pageFlip=pi;''')
s=s.replace('if(n>66 && b<82)','if(n>76 && b<85)')
write('orbit.js',s)
