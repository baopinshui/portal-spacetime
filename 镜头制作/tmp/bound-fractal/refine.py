from pathlib import Path
d=Path('tmp/bound-fractal')
p=d/'orbit.js';s=p.read_text(encoding='utf-8-sig');s=s[:s.index('window.scout=')]+s[s.index(' return {frames:490,period'):]
s=s.replace('if(left){\n     const z=ease((n-221)/255),yaw=mix(2.96,3.105,z),pitch=mix(-.245,-.155,z);','const z=ease((n-221)/255),yaw=mix(3.065,2.94,z),pitch=mix(-.16,-.32,z);\n   if(left){').replace('Math.log(22)','Math.log(13)').replace('ease((n-229)/27)),left','ease((n-229)/27),yaw,pitch),left')
p.write_text(s,encoding='utf8')
p=d/'surface.js';s=p.read_text(encoding='utf-8-sig').replace('cam,h,laps,mark){','cam,h,laps,mark,yaw,pitch){').replace('.043+.18*wire','.065+.29*wire').replace('pa=project(world([p[0]-.12,p[1],p[2]]))','pa=project(world([p[0]+.15*Math.cos(pitch)*Math.cos(yaw),p[1]+.15*Math.sin(t)*Math.sin(pitch),p[2]+.15*Math.cos(t)*Math.sin(pitch)]))').replace('   // Dashed runs identify the brief pieces occluded by the opposite fold.','   // The camera is a diagram marker; keep it readable through the foreground sheet.')
s=s.replace('     dotMark(orbit(end),8.6','     if(laps>.075){dotMark(orbit(start),5,[.12,.19,.20,1],.00062);dotMark(orbit(start),3.1,[1.,.96,.79,1],.00065);}\n     dotMark(orbit(end),8.6')
p.write_text(s,encoding='utf8')
