from pathlib import Path
d=Path('tmp/time-machine-direct-return');src=Path('tmp/time-machine-second-pass')
s=(src/'shot.js').read_text('utf-8-sig');i=s.index(' const lastK=');s=s[:i]+"""
 const first=1982,cut=2207-first,join=cut+161;
 const S0=animation(times,first),start=follower(first,S0),E0=start.state.q;
 const look0=unit(PortalMotion.boost(start.E[2],mul(camV,-1)).slice(1));
 const restSight=(eye,vel)=>unit(mul(PortalMotion.boost([1,...mul(unit(sub(waiting,eye)),-1)],mul(vel,-1)).slice(1),-1));
 const yaw=d=>Math.atan2(d[0],d[2]),pitch=d=>Math.asin(d[1]),wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
 const sight0=restSight(E0,camV),offsetYaw=wrap(yaw(look0)-yaw(sight0)),offsetPitch=pitch(look0)-pitch(sight0);
 const t0=exit+(S0-sout)/.6,deltaClock=start.coordinateTime-t0;
 const a0=Math.atan2(E0[0]-waiting[0],E0[2]-waiting[2]),a1=Math.atan2(parked[0]-waiting[0],parked[2]-waiting[2]);
 const arc=wrap(a1-a0),r0=Math.hypot(E0[0]-waiting[0],E0[2]-waiting[2]),r1=Math.hypot(parked[0]-waiting[0],parked[2]-waiting[2]);
 window.returnFrame=k=>{
   const track=ramp(k,-1,120),move=ramp(k,0,340),brake=ramp(k,0,176);
   const angle=a0+arc*move,r=mix(r0,r1,move)+.80*Math.sin(Math.PI*move);
   const eye=add(waiting,[Math.sin(angle)*r,mix(E0[1]-waiting[1],parked[1]-waiting[1],move)+.2*Math.sin(Math.PI*move),Math.cos(angle)*r]);
   const speed=mul(unit(camV),Math.tanh((1-brake)*Math.atanh(beta)));
   const sight=restSight(eye,speed),az=yaw(sight)+(1-track)*offsetYaw,el=pitch(sight)+(1-track)*offsetPitch;
   const dir=[Math.cos(el)*Math.sin(az),Math.sin(el),Math.cos(el)*Math.cos(az)];
   const aim=unit(mix(dir,initialDir,ramp(k,260,385)));
   const t=animation([[0,t0],[96,t0+.5],[190,t0+3],[265,253],[338,295],[join,animation(times,1548)]],k);
   const p=pose(eye,add(eye,aim),t+deltaClock*(1-move),speed);
   view(p,mix(85,57+19*ramp(1548,1370,1560),move),0,1920);
   ctx.drawImage(canvas,0,0);panel(1982,t/24,t*.6/24);
   return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 return {E0,waiting,r0,arc,offsetYaw,offsetPitch,t0};
};
"""
(d/'shot.js').write_text(s,'utf8')
r=(src/'render.cjs').read_text('utf-8-sig');i=r.index('const frames=');j=r.index(';',i)
r=r[:i]+"const frames=process.argv.includes('--check')?[0,16,35,55,80,110,145,195,225,270,320,385]:Array.from({length:386},(_,i)=>i)"+r[j:];(d/'render.cjs').write_text(r,'utf8')
(d/'sheet.py').write_text((src/'sheet.py').read_text('utf-8-sig').replace('time-machine-second-pass','time-machine-direct-return'),'utf8')
