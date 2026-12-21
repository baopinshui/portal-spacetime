from pathlib import Path
import sys
w=Path(__file__).resolve().parent
root=w.parents[1]
old=w.parent/'chapter-six-matched-flip'
full=(old/'scene.html').read_text('utf8')
mark='syncParameters();syncCameraUI();initialize();'
code=full[full.index('(()=>{window.beginMatched='):full.index(mark,full.index('(()=>{window.beginMatched='))]
code=code.replace('  const zero=pose(-1)', (w/'diagnostics.js').read_text('utf8')+'\n  const zero=pose(-1)')
baseline='--before' in sys.argv
native=((w/'before.html') if baseline else (root/'portal_realtime_v3_3.html')).read_text('utf-8-sig')
assert native.count(mark)==1
(w/('scene-before.html' if baseline else 'scene.html')).write_text(native.replace(mark,code+mark),'utf8')
