from pathlib import Path
d=Path('tmp/time-machine-close-return');src=Path('tmp/time-machine-roll')
s=(src/'shot.js').read_text('utf8');s=s[:s.index(' const first=1982')]
s+="""
 const first=1982,cut=225,join=cut+161;
 const startS=animation(times,first),start=follower(first,startS),origin=start.state.q,lab0=exit+(startS-sout)/.6;
 const look0=unit(PortalMotion.boost(start.E[2],mul(camV,-1)).slice(1));
 const restRay=(point,eye,speed)=>unit(mul(PortalMotion.boost([1,...mul(unit(sub(point,eye)),-1)],mul(speed,-1)).slice(1),-1));
 const wrap=x=>Math.atan2(Math.sin(x),Math.cos(x));
 function edgeAngle(p,speed){
   const axes=p.E.map(e=>PortalMotion.boost(e,mul(speed,-1)).slice(1));
   const coord=q=>{const v=restRay(q,p.state.q,speed);return [dot(v,axes[0])/dot(v,axes[2]),-dot(v,axes[1])/dot(v,axes[2])];};
   const a=coord(add(waiting,[.32,.5,0])),b=coord(add(waiting,[-.32,.5,0]));
   return Math.atan2(b[1]-a[1],b[0]-a[0]);
 }
 const edge0=edgeAngle(start,camV),prevS=animation(times,first-1),prev=follower(first-1,prevS),edgeRate=wrap(edge0-edgeAngle(prev,camV));
 const local0=sub(origin,waiting),behind=[0,.39,-2.4],finalFov=56;
 const replayKeys=[[161,1548],[198,1585],[258,1688],[281,1713],[306,1760],[353,1882],[380,1970],[410,2040],[437,2206]];
 function trackCoord(keys,k){return animation(keys,k);}
 const tok=(i,a)=>[[0,local0[i]],...a];
 const kx=tok(0,[[44,-.89],[90,-.28],[134,.04],[183,.19],[251,.09],[325,0],[386,0]]);
 const ky=tok(1,[[44,2.46],[90,1.83],[134,1.67],[183,1.54],[251,.98],[325,.42],[386,.39]]);
 const kz=tok(2,[[44,.12],[90,.12],[134,-.08],[183,-.72],[251,-1.79],[325,-2.37],[386,-2.40]]);
 const temporal=[[0,lab0],[36,lab0+.21],[90,lab0+4.6],[155,lab0+18],[225,lab0+31],[338,304],[join,animation(times,1548)]];
 window.returnFrame=k=>{
   const retrace=ramp(k,0,52);
   const origK=first+Math.min(k,52),os=animation(times,origK),op=follower(origK,os);
   const wide=ramp(k,369,452),coordinates=[kx,ky,kz].map(a=>trackCoord(a,k));
   const eye=mix(op.state.q,mix(add(waiting,coordinates),parked,wide),retrace);
   const speed=mul(unit(camV),Math.tanh((1-ramp(k,14,148))*Math.atanh(beta)));
   const anchor=add(waiting,[0,.35*(1-ramp(k,155,304)),0]);
   const relative=restRay(anchor,eye,speed),from=unit(PortalMotion.boost(op.E[2],mul(camV,-1)).slice(1));
   const aim=unit(mix(unit(mix(from,relative,ramp(k,0,72))),initialDir,wide));
   const g=animation(replayKeys,k-cut);
   const time=k<=join?animation(temporal,k):animation(times,g);
   const t=mix(op.coordinateTime,time+(start.coordinateTime-lab0)*(1-ramp(k,0,220)),retrace);
   const p=pose(eye,add(eye,aim),t,speed);
   const actual=edgeAngle(p,speed);
   const end=edgeAngle(pose(add(waiting,behind),waiting,0),zero);
   const desired=edge0+wrap(end-edge0)*ramp(k,0,305)+edgeRate*k*Math.exp(-k/25);
   const incomingRoll=edgeAngle(op,camV);
   const angle=wrap(mix(incomingRoll,desired,retrace)-actual)*(1-ramp(k,270,369));
   const cs=Math.cos(angle),sn=Math.sin(angle),[right,upAxis]=p.E;
   p.E[0]=right.map((q,i)=>cs*q+sn*upAxis[i]);p.E[1]=upAxis.map((q,i)=>cs*q-sn*right[i]);
   const fov=mix(animation([[0,85],[60,76],[111,65],[185,63],[267,58],[340,finalFov]],k),57+19*ramp(g,1370,1560),wide);
   view(p,fov,0,1920);ctx.drawImage(canvas,0,0);
   const lab=mix(exit+(os-sout)/.6,time,retrace);
   panel(first,lab/24,lab*.6/24);return film.toDataURL('image/jpeg',.965).split(',')[1];
 };
 return {edge0:edge0*180/Math.PI,edgeRate:edgeRate*180/Math.PI,local0};
};
"""
(d/'shot.js').write_text(s,'utf8')
r=(src/'render.cjs').read_text('utf8');i=r.index('const frames=');j=r.index(';',i)
r=r[:i]+"const frames=process.argv.includes('--check')?[0,24,48,72,92,110,140,168,195,225,251,290,330,350,386,420,452]:Array.from({length:453},(_,i)=>i)"+r[j:];(d/'render.cjs').write_text(r,'utf8')
(d/'sheet.py').write_text((src/'sheet.py').read_text('utf8').replace('time-machine-roll','time-machine-close-return'),'utf8')
