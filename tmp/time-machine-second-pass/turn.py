from pathlib import Path
d=Path('tmp/time-machine-second-pass');p=d/'shot.js';s=p.read_text('utf8')
i=s.index('     const sight=');j=s.index('     t=animation',i)
s=s[:i]+'''     const sight=unit(sub(waiting,eye)),initialSight=unit(sub(waiting,startPoint));
     const originalRay=PortalMotion.boost([1,...mul(startLook,-1)],camV);
     const originalLab=unit(mul(originalRay.slice(1),-1));
     const yaw0=Math.atan2(originalLab[0],originalLab[2]),yaw1=Math.atan2(initialSight[0],initialSight[2]);
     const deltaYaw=Math.atan2(Math.sin(yaw1-yaw0),Math.cos(yaw1-yaw0));
     const yaw=yaw0+deltaYaw*turn+da*u;
     const pitch=mix(Math.asin(originalLab[1]),Math.asin(sight[1]),turn);
     const labDir=[Math.cos(pitch)*Math.sin(yaw),Math.sin(pitch),Math.cos(pitch)*Math.cos(yaw)];
     const ray=PortalMotion.boost([1,...mul(labDir,-1)],mul(speed,-1));
     const aim=unit(mix(unit(mul(ray.slice(1),-1)),initialDir,ramp(k,92,159)));
'''+s[j:]
p.write_text(s,'utf8')
