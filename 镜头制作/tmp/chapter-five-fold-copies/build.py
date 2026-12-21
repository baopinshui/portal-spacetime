from pathlib import Path

work = Path(__file__).resolve().parent
template = Path('剪辑/场景模板/绿板桌面/desk.html').read_text('utf8')
end = template.index('</script>', template.index('root.PortalPaperRender={frame:')) + len('</script>')
page = template[:end]

def replace(old, new):
    global page
    assert page.count(old) == 1, old
    page = page.replace(old, new)

replace('out vec3 world,N,unscaledPaper;', '''uniform mat3 copyRotation;
uniform float copyOpacity;
uniform vec3 copyOffset,copyPivot;
out vec3 world,N,unscaledPaper;''')
replace('  if(shadowPass){gl_Position=lightMatrix', '''  if(kind!=0 && copyOpacity>0.){
    world=copyPivot+copyRotation*(world-copyPivot)+copyOffset;
    N=copyRotation*N;
  }
  if(shadowPass){gl_Position=lightMatrix''')
replace('uniform float ink,fold,paperLift,softPaper,flatten;', '''uniform float copyOpacity;
uniform float ink,fold,paperLift,softPaper,flatten;''')
replace('  color=vec4(paper,1.);', '  color=vec4(paper,copyOpacity>0.?copyOpacity:1.);')
replace("const names='signatureInk", "const names='copyRotation copyOpacity copyOffset copyPivot signatureInk")
replace("const s=window.paperState||", "let s=window.paperState||")
replace("    if(window.chPass!=='bare')drawPaper();", """    drawPaper();
    if(window.paperCopies.length){
      const original=s;
      function stage(state){
        s=state;gl.uniform1f(U.fold,s.fold);
        gl.uniform4f(U.build,s.cut,s.arc,s.sweep,s.guide);
        gl.uniform1f(U.diagramRelief,s.relief);
      }
      gl.enable(gl.BLEND);
      gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
      for(const copy of window.paperCopies){
        stage(copy.state);
        gl.uniform3fv(U.copyPivot,copy.pivot);
        gl.uniformMatrix3fv(U.copyRotation,false,copy.rotation);
        gl.uniform1f(U.copyOpacity,copy.opacity);
        gl.uniform3fv(U.copyOffset,copy.offset);
        // Composite the nearest surface of each translucent copy once.
        // The original paper and the desktop already occupy the depth buffer.
        gl.colorMask(false,false,false,false);
        drawPaper();
        gl.colorMask(true,true,true,true);
        gl.depthFunc(gl.EQUAL);gl.depthMask(false);
        drawPaper();
        gl.depthMask(true);gl.depthFunc(gl.LESS);
      }
      gl.disable(gl.BLEND);
      gl.uniform1f(U.copyOpacity,0);
      stage(original);
    }""")
shot = (work/'shot.js').read_text('utf8')
(work/'scene.html').write_text(page+'<script>'+shot+'</script></body></html>', 'utf8')
