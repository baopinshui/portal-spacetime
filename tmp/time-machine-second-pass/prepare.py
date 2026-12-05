from pathlib import Path
d=Path('tmp/time-machine-second-pass');p=Path('tmp/time-machine-pass')
s=(p/'shot.js').read_text('utf-8-sig')
s=s[:s.index(' function tag(')]
s+="""
 const lastK=2206, lastS=animation(times,lastK),lastPose=follower(lastK,lastS);
 const endTime=exit+(lastS-sout)/.6,startPoint=lastPose.state.q;
 const startLook=unit(PortalMotion.boost(lastPose.E[2],mul(camV,-1)).slice(1));
 const polar=p=>Math.atan2(p[0]-waiting[0],p[2]-waiting[2]);
 const a0=polar(startPoint),a1=polar(parked),da=Math.atan2(Math.sin(a1-a0),Math.cos(a1-a0));
 const r0=Math.hypot(startPoint[0]-waiting[0],startPoint[2]-waiting[2]);
 const r1=Math.hypot(parked[0]-waiting[0],parked[2]-waiting[2]);
 const replayKeys=[[161,1548],[198,1585],[258,1688],[281,1713],[306,1760],[353,1882],[380,1970],[410,2040],[437,2206]];
 const worldTime=s=>s<=enter?s:s>=sout?exit+(s-sout)/.6:mix(enter,exit,(s-enter)/(sout-enter));
 window.returnFrame=k=>{
   let p,t,fov;
   if(k<161){
     const u=ramp(k,0,159),turn=ramp(k,3,117);
     const angle=a0+da*u,r=mix(r0,r1,u)+.67*Math.sin(Math.PI*u);
     const eye=add(waiting,[r*Math.sin(angle),mix(startPoint[1]-waiting[1],parked[1]-waiting[1],u)+.45*Math.sin(Math.PI*u),r*Math.cos(angle)]);
     const speed=mul(unit(camV),Math.tanh((1-ramp(k,0,126))*Math.atanh(beta)));
     const sight=unit(sub(waiting,eye));
     const light=PortalMotion.boost([1,...mul(sight,-1)],mul(speed,-1));
     const towards=unit(mul(light.slice(1),-1));
     const aim=unit(mix(unit(mix(startLook,towards,turn)),initialDir,ramp(k,92,159)));
     t=animation([[0,endTime],[60,endTime+2.5],[117,282],[161,animation(times,1548)]],k);
     p=pose(eye,add(eye,aim),t+(lastPose.coordinateTime-endTime)*(1-u),speed);
     fov=mix(85,57+19*ramp(1548,1370,1560),u);
   }else{
     const g=animation(replayKeys,k),s=animation(times,g);t=worldTime(s);
     p=s<330?pose(parked,add(parked,initialDir),s):follower(g,s);
     fov=57+19*ramp(g,1370,1560)+9*ramp(g,1740,1910);
   }
   view(p,fov,0,1920);ctx.drawImage(canvas,0,0);panel(2206,t/24,t*.6/24);
   return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 return {frames:438,angle:da,startPoint,parked,lastS,endTime};
};
"""
(d/'shot.js').write_text(s,'utf8')
r=(p/'render.cjs').read_text('utf-8-sig')
start=r.index('const frames=');end=r.index(';',start)
r=r[:start]+"const frames=process.argv.includes('--check')?[0,35,67,90,124,160,198,239,258,281,306,353,380,410,437]:Array.from({length:438},(_,i)=>i)"+r[end:]
(d/'render.cjs').write_text(r,'utf8')
