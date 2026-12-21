from pathlib import Path
d=Path('tmp/time-machine-right-arc');src=Path('tmp/time-machine-close-return')
s=(src/'shot.js').read_text('utf-8-sig')
s=s[:s.rindex(' const first=1982')]+'''
 const first=1957,cut=250,join=cut+161;
 const replay=prepareReplay(source,setup);
 const ss=animation(times,first),start=follower(first,ss),lp=sub(start.state.q,waiting);
 const prevS=animation(times,first-1),prev=follower(first-1,prevS);
 const t0=start.coordinateTime,lab0=exit+(ss-sout)/.6,lag=t0-lab0;
 const behind=[0,.41,-2.55],duration=8;
 // -X is screen right when looking through the waiting cube towards the oncoming B (+Z).
 // The first two control vectors retain the incoming velocity and zero acceleration.
 const step=mul(camV,duration/6);
 const path=[lp,add(lp,step),add(lp,mul(step,2)),[-3.05,2.23,-1.63],[-1.94,1.12,-2.58],behind,behind];
 const derivative=path.slice(1).map((p,i)=>mul(sub(p,path[i]),6/duration));
 function bezier(points,u){let row=points;while(row.length>1)row=row.slice(1).map((v,i)=>mix(row[i],v,u));return row[0];}
 const restRay=(q,eye,speed)=>unit(mul(PortalMotion.boost([1,...mul(unit(sub(q,eye)),-1)],mul(speed,-1)).slice(1),-1));
 const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
 function vertical(p,speed){
   const ax=p.E.map(e=>PortalMotion.boost(e,mul(speed,-1)).slice(1));
   const uv=q=>{const v=restRay(q,p.state.q,speed);return [dot(v,ax[0])/dot(v,ax[2]),-dot(v,ax[1])/dot(v,ax[2])];};
   const a=uv(add(waiting,[0,-.33,0])),b=uv(add(waiting,[0,.33,0]));return Math.atan2(b[1]-a[1],b[0]-a[0]);
 }
 const tilt0=vertical(start,camV),tiltRate=wrap(tilt0-vertical(prev,camV)),endTilt=-Math.PI/2;
 const dt=t0-prev.coordinateTime;
 const targetTime=animation(times,1548);
 // Cubic Hermite over the first 43 frames retains the prior shot's measured time derivative.
 function clockDelta(k){
   if(k<43){const u=k/43,T=1.0;return (u*u*(3-2*u))*T+43*(u*(1-u)**2*dt+u*u*(u-1)*.040);}
   if(k<169)return 1+(k-43)*.04;
   return animation([[43,1],[169,6.04],[218,8],[256,13],[310,26],[361,50],[join,targetTime-t0]],k);
 }
 window.returnFrame=k=>{
   if(k>=join)return replay(k-cut);
   const elapsed=clockDelta(k),u=Math.min(1,elapsed/duration);
   const eye=add(waiting,bezier(path,u)),speed=bezier(derivative,u);
   const aimPoint=add(waiting,[0,.19*Math.sin(Math.PI*u),0]);
   const follow=unit(PortalMotion.boost(follower(first+Math.min(k,48),animation(times,first+Math.min(k,48))).E[2],mul(camV,-1)).slice(1));
   const aim=unit(mix(follow,restRay(aimPoint,eye,speed),ramp(k,0,84)));
   const p=pose(eye,add(eye,aim),t0+elapsed,speed);
   const tilt=vertical(p,speed);
   const target=tilt0+wrap(endTilt-tilt0)*ease(u)+tiltRate*k*Math.exp(-k/22);
   const roll=wrap(target-tilt),cs=Math.cos(roll),sn=Math.sin(roll),[r,y]=p.E;
   p.E[0]=r.map((q,i)=>cs*q+sn*y[i]);p.E[1]=y.map((q,i)=>cs*q-sn*r[i]);
   const fov=animation([[0,85],[26,83],[90,54],[160,49],[218,61],[join,61]],k);
   view(p,fov,0,1920);ctx.drawImage(canvas,0,0);
   const lab=t0+elapsed-lag*(1-ease(u));panel(first,lab/24,lab*.6/24);
   window.arcInfo={k,u,rel:sub(eye,waiting),speed};
   return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 return {lp,camV,tilt0:tilt0*180/Math.PI,tiltRate:tiltRate*180/Math.PI,dt,path};
};
'''
(d/'shot.js').write_text(s,'utf8')
r=(src/'render.cjs').read_text('utf8');i=r.index('const frames=');j=r.index(';',i)
r=r[:i]+"const frames=process.argv.includes('--check')?[0,20,40,60,80,100,120,145,170,195,218,270,385,410,411,470,520,566,625,687]:Array.from({length:688},(_,i)=>i)"+r[j:]
(d/'render.cjs').write_text(r,'utf8')
(d/'sheet.py').write_text((src/'sheet.py').read_text('utf8').replace('time-machine-close-return','time-machine-right-arc'),'utf8')
