from pathlib import Path
import base64
r=Path('tmp/chapter-two');src=Path('tmp/paper-collapse')
h=(src/'desk.html').read_text(encoding='utf-8-sig').replace('alpha:false,antialias:true,depth:true','alpha:true,antialias:true,depth:true')
h=h.replace('    if(s.stripOnly){','''    if(window.chPass==='subject'){
      gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);drawPaper();return canvas;
    }
    if(s.stripOnly){''')
h=h.replace('    drawPaper();\n    if(s.ink>0)',"    if(window.chPass!=='bare')drawPaper();\n    if(s.ink>0)")
h=h.replace("if(f.shot.kind==='paperFilm'){ctx.drawImage", "if(f.shot.kind==='paperFilm'){window.chapterFrame=f;ctx.drawImage")
(r/'desk.html').write_text(h,encoding='utf-8')
s=(src/'scene.js').read_text(encoding='utf-8-sig');s=s[:s.index(' const scaleBar=')]
s+=" const mark=new Image();mark.src='data:image/png;base64,"+base64.b64encode((src/'cross.png').read_bytes()).decode()+"';window.markReady=mark.decode();\n"
(r/'base.js').write_text(s,encoding='utf-8')
renderer=(src/'render.cjs').read_text(encoding='utf-8-sig').replace("await ev(fs.readFileSync(path.join(dir,'scene.js'),'utf8'));","await ev(fs.readFileSync(path.join(dir,'base.js'),'utf8')+fs.readFileSync(path.join(dir,'shot.js'),'utf8'));").replace('window.stressLegendReady','window.markReady')
i=renderer.index('const frames=');j=renderer.index('const end=',i)
renderer=renderer[:i]+'''const frames=check?[15872,16060,16215,16265,16302,16377,16452,16500,16513,16705,16900]:Array.from({length:1029},(_,i)=>15872+i);
'''+renderer[j:]
renderer=renderer.replace("'large-grid.mp4'","'master.mp4'").replace("'flow-grid.mp4'","'master.mp4'")
(r/'render.cjs').write_text(renderer,encoding='utf-8')
