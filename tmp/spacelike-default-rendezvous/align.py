from pathlib import Path
import json
d=Path('tmp/spacelike-default-rendezvous');p=d/'shot.js';s=p.read_text('utf-8-sig')
i=s.index(' const lastK=2206');j=s.index(' const snapshot=',i)
p0,p1,p2,p3=json.loads((d/'incoming.json').read_text('utf8'))
s=s[:i]+' const incoming='+json.dumps(p2,separators=(',',':'))+';\n const startPoint=incoming.eye,endTime=incoming.lab;\n'+s[j:]
s=s.replace(' const lastRay=PortalMotion.boost([1,...mul(startLook,-1)],camV);',' const lastRay=PortalMotion.boost([1,...mul(incoming.axes[2],-1)],incoming.speed);').replace('lastPose.coordinateTime','incoming.t')
s=s.replace('const speed=mul(unit(camV),Math.tanh((1-w)*Math.atanh(beta)));','const speed=mul(incoming.speed,1-w);').replace('incoming.t+.012*k',f'incoming.t+{p3["t"]-p2["t"]:.12f}*Math.min(k,135)').replace('mix(85,66,ramp(k,9,127))','mix(incoming.fov,66,ramp(k,9,127))')
p.write_text(s,'utf8')
r=(d/'render.cjs').read_text('utf8').replace("process.argv.includes('--scout')?'scout':'delivery'","process.argv.includes('--scout')?'pickup-scout':'pickup'");(d/'pickup.cjs').write_text(r,'utf8')
