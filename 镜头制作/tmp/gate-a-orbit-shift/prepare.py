from pathlib import Path
d=Path('tmp/gate-a-orbit-shift')
a=Path('tmp/holonomy-paper-move/shot.js').read_text('utf-8-sig')
b=Path('tmp/gate-a-proper-clock-close/shot.js').read_text('utf-8-sig')
a=a[a.index('  const focus=W.worldEvent'):a.index('  return {frames:')].replace('window.returnFrame=k=>{','const splitFrame=k=>{\n    window.shiftAmount=ease(k-121,30);')
b=b.replace('  window.shiftAmount=0; const firstWorldFrame=1579;','  const firstWorldFrame=1579;')
b=b.replace('  window.returnFrame=j=>{','  const nearFrame=j=>{\n    window.shiftAmount=1;')
b=b.replace('+.025*settle','+.00062*rampDistance(j-112,112)')
b=b.replace('  return {frames:403};', '  window.returnFrame=k=>k<firstWorldFrame?splitFrame(k):nearFrame(k-firstWorldFrame);\n  return {frames:2750};')
pos=b.index('  const firstWorldFrame=1579;')
# Encapsulate the two camera rigs so their local variable names can stay unchanged.
b=b[:pos]+'  const splitFrame=(()=>{\n'+a+'  return splitFrame;\n  })();\n'+b[pos:]
(d/'shot.js').write_text(b,'utf8')
r=Path('tmp/gate-a-proper-clock-close/render.cjs').read_text('utf-8-sig')
r=r.replace('[0,52,123,190,230,320,402]:Array.from({length:403},(_,i)=>i)','[121,151,970,1578,1579,1809,1981,2250,2510,2749]:Array.from({length:2750-121},(_,i)=>i+121)')
(d/'render.cjs').write_text(r,'utf8')
