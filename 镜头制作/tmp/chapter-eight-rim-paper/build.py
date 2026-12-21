from pathlib import Path
w=Path(__file__).resolve().parent
root=w.parents[1]
s=(root/'剪辑/场景模板/绿板桌面/desk.html').read_text('utf8')
s=s[:s.index('<script data-source="embedding/render.js">')]
def change(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b)
change("const names='signatureInk","const names='tilePose tileFx signatureInk")
change('uniform float ink,fold,paperLift,softPaper,flatten;', 'uniform vec4 tilePose,tileFx;\nuniform float ink,fold,paperLift,softPaper,flatten;')
change('  color=vec4(paper,1.);\n}\x60;', (w/'decal.glsl').read_text()+'\n  color=vec4(paper,1.);\n}\x60;')
change('    gl.uniform4f(U.stock,g.R,g.h,g.X,g.Y);','    gl.uniform4fv(U.tilePose,window.tilePose);gl.uniform4fv(U.tileFx,window.tileFx);\n    gl.uniform4f(U.stock,g.R,g.h,g.X,g.Y);')
change('if(kind!=0)world=mix(vec3(0.,stock.w+1.57079632679*stock.y,.045-stock.y),world,.5);','''if(kind!=0){
   vec3 mount=vec3(0.,(stock.w+1.57079632679*stock.y)*.5,deskZ+.058+.90*stock.y);
   world=mount+.90*(world-vec3(0.,0.,paperLift+.045));
  }''')
change('right=C.unit(cross(forward,[0,0,1])),up=cross(right,forward);','right=C.unit(cross(forward,cam.up||[0,0,1])),up=cross(right,forward);')
# refine both surfaces which share the aperture seam
a=s.index("  range('cutSheet',"); b=s.index("    range(upper?'upperInk'",a)
q=s[a:b].replace('i<=40','i<=160').replace('Math.PI/80','Math.PI/320').replace('i===40','i===160').replace('1?80:2','1?320:2').replace('2,28,','2,112,')
s=s[:a]+q+s[b:]
change('straight=2*28*6','straight=2*112*6')
(w/'scene.html').write_text(s+'<script>\n'+(w/'motion.js').read_text('utf8')+'\n</script></body></html>','utf8')
src=(w.parent/'chapter-five-embedding-front/render.cjs').read_text('utf8')
src=src[:src.index('const option=')].replace("typeof limitFrame","typeof renderFrame").replace("await fetch('http://localhost:","await fetch('http://127.0.0.1:")
(w/'render.cjs').write_text(src+(w/'loop.cjs').read_text('utf8'),'utf8')
