from pathlib import Path
d=Path('tmp/overhead-desk')
p=d/'desk.html'
s=p.read_text('utf8').replace('float ceiling=mix(-stock.y-.12,.16,opening);','float ceiling=-.018;').replace('radial < (stock.y+1.6)*opening','unscaledPaper.x < mix(-9.5,9.6,opening)')
p.write_text(s,'utf8')
p=d/'desk.js'
s=p.read_text('utf8').replace('ribbon(run,data.lineWidth','if(data.faceObserver)ribbon(run,.098,[.38,.18,.004]);\n      ribbon(run,data.lineWidth')
p.write_text(s,'utf8')
p=d/'patch.js'
s=p.read_text('utf8').replace('4.55*take','6.85*take')
p.write_text(s,'utf8')
p=d/'orbit.js'
s=p.read_text('utf8').replace('drop=4.7*follow','drop=4.7').replace('const target=blend3(oldAim,inWorld(localAim),follow);','const target=inWorld(localAim);').replace('1.45-4.75*take','1.45-7.1*take').replace('const az=mix(az0,-1.23,follow),el=mix(el0,1.10+.14*settle,follow);','const az=-1.23,el=1.10+.045*settle;').replace('const range=mix(r0,12.6-4.4*take+.7*settle,follow);','const range=12.6-4.4*take-2.1*settle;').replace('fov:mix(62,43,follow)','fov:43').replace('data.lineWidth=.043','data.lineWidth=.057')
p.write_text(s,'utf8')
