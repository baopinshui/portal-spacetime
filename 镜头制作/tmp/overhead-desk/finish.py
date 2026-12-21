from pathlib import Path
d=Path('tmp/overhead-desk')
p=d/'desk.js'
s=p.read_text('utf8').replace('accent?(window.orbitAccent||0):0','data.faceObserver?(width<.08?.74:.19):(accent?(window.orbitAccent||0):0)')
p.write_text(s,'utf8')
p=d/'patch.js';s=p.read_text('utf8').replace('if(secondOpacity===1||secondOpacity===0){paint',"""if(n>=162){ctx.shadowColor='rgba(31,47,43,.30)';ctx.shadowBlur=22;ctx.shadowOffsetX=10;ctx.shadowOffsetY=20;}
    if(secondOpacity===1||secondOpacity===0){paint""");p.write_text(s,'utf8')
p=d/'desk.html';s=p.read_text('utf8').replace('boundLaps;uniform vec2 cageState','unusedBoundLaps;uniform vec2 cageState')
# Remove the unused work-in-progress uniforms.
s=s.replace('uniform float unusedBoundLaps;','').replace(' opening boundLaps pageFlip',' opening pageFlip').replace('gl.uniform1f(U.boundLaps,window.boundLaps||0);','').replace('    float radial=length(vec2(max(abs(unscaledPaper.x)-stock.x,0.),unscaledPaper.y));','')
p.write_text(s,'utf8')
