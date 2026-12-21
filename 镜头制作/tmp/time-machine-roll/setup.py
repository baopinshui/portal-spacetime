from pathlib import Path
d=Path('tmp/time-machine-roll');src=Path('tmp/time-machine-direct-return')
s=(src/'shot.js').read_text('utf-8-sig').replace('const arc=wrap(a1-a0)','const arc=a1-a0')
s=s.replace('const eye=add(waiting,','const orbitalEye=add(waiting,')
i=s.index('   const speed=mul(unit(camV)',s.index('const orbitalEye=add(waiting,'))
s=s[:i]+'''   const blend=ramp(k,0,48),incomingS=animation(times,first+Math.min(48,k));
   const incoming=follower(first+Math.min(48,k),incomingS);
   const eye=mix(incoming.state.q,orbitalEye,blend);
'''+s[i:]
s=s.replace('const aim=unit(mix(dir,initialDir,ramp(k,260,385)));','const aim=unit(mix(unit(PortalMotion.boost(incoming.E[2],mul(camV,-1)).slice(1)),unit(mix(dir,initialDir,ramp(k,260,385))),blend));')
s=s.replace('t+deltaClock*(1-move),speed);','mix(incoming.coordinateTime,t+deltaClock*(1-move),blend),speed);')
s=s.replace('panel(1982,t/24,t*.6/24);','const lab=mix(exit+(incomingS-sout)/.6,t,blend);panel(1982,lab/24,lab*.6/24);')
(d/'shot.js').write_text(s,'utf8')
(d/'render.cjs').write_text((src/'render.cjs').read_text('utf-8-sig'),'utf8')
(d/'sheet.py').write_text((src/'sheet.py').read_text('utf-8-sig').replace('time-machine-direct-return','time-machine-roll'),'utf8')
