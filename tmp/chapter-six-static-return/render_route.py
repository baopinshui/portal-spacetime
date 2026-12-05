from pathlib import Path
import json
w=Path(__file__).resolve().parent
c=Path((w/'cachedir.txt').read_text('utf8'))
s=(w.parent/'chapter-six-axis-flight/scene.html').read_text('utf8');start=s.index('window.beginWait=async function(width)')
i=s.index('  const rad=1.58',start);j=s.index('  const film=document',i)
route=json.loads((c/'route.json').read_text('utf8'))
s=s[:i]+'  const path='+json.dumps(route['frames'],separators=(',',':'))+';\n'+s[j:]
s=s.replace('const p=path[k];camera.state=p.state','const p=path[k-1504];camera.mode=p.mode;camera.state=p.state')
i=s.index('    const spread=ease(k,462,534)',start);j=s.index('    draw(view,true)',i)
s=s[:i]+'    settings.fov=122;\n'+s[j:]
i=s.index('  return {eye,aim:f',start);j=s.index('\n};',i)
s=s[:i]+'  return {width,height,actual:[canvas.width,canvas.height],frames:path.length};'+s[j:]
(c/'entry.html').write_text(s,'utf8')
r=(w.parent/'chapter-six-axis-flight/render.cjs').read_text('utf8').replace("'probe.html':'scene.html'","'probe.html':'entry.html'").replace('range(0,1396)','range(1504,1975)')
(c/'entry.cjs').write_text(r,'utf8')
