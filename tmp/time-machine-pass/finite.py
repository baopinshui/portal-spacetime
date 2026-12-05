from pathlib import Path
d=Path('tmp/time-machine-pass');p=d/'shot.js';s=p.read_text('utf-8-sig').replace('if(k<=666){','window.startingGates=k<=666;\n   if(k<=666){');p.write_text(s,'utf8')
for p in [d/'launch.cjs',d/'render.cjs']:
 s=p.read_text('utf8').replace('const floorLighting = html.replace(','''const floorLighting = html.replace('function build(object,geometry,options={}){', "function build(object,geometry,options={}){if(window.startingGates&&object.id==='incoming-lab-clock'&&!options.properRange)options={...options,properRange:[-Infinity,24]};").replace(''');p.write_text(s,'utf8')
