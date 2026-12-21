from pathlib import Path
import os
d=Path('tmp/spacelike-camera-time');prior=Path('tmp/spacelike-horizontal-reset')
s=(prior/'shot.js').read_text('utf8')
i=s.index(' const P=trace.period');j=s.index(' const lastRay=',i)
s=s[:i]+''' const P=trace.period,vc=loop.velocity[2],gap=1.75;
 const launch=696,matched=1012,N=1180,fps=60;
 const rapidity=Math.atanh(vc),alpha=rapidity*fps/(matched-launch);
 const gamma=Math.cosh(rapidity),spatialU=Math.sinh(rapidity);
 const coast=(N-1-matched)/fps,lap=vc*P/2;
 const zFinal=-2.83,clockReference=1.5*P;
 const accelDistance=(gamma-1)/alpha,accelLabTime=spatialU/alpha;
 const zStart=lap+zFinal-accelDistance-spatialU*coast;
 const accelT=clockReference+(lap+zFinal+gap)/vc-accelLabTime-gamma*coast;
 const entry=[-1.28,.74,zStart],wide=[-17.8,10.2,-27],wideAim=[0,.4,-2];
'''+s[j:]
i=s.index(' const launch=696',s.index(' function pull('));j=s.index(' function approach(',i)
s=s[:i]+''' // Static-observer mode uses lab time until the camera accelerates.
 // For constant proper acceleration integrate U=(cosh eta,0,0,sinh eta) exactly.
 function trajectory(k){
   const tau=(k-launch)/fps;
   if(tau<0)return {tau,t:accelT+tau,travel:0,v:0,g:1};
   const a=Math.min(tau,(matched-launch)/fps),coast=tau-a,eta=alpha*a;
   const g=Math.cosh(eta),w=Math.sinh(eta);
   return {tau,t:accelT+w/alpha+g*coast,travel:2*Math.sinh(eta/2)**2/alpha+w*coast,v:Math.tanh(eta),g};
 }
 const basis4=[[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]];
 function followLoop(k,z){
   const cameraZ=zStart+z.travel,cubeZ=vc*(z.t-clockReference),gapLab=cubeZ-cameraZ;
   const ahead=gapLab/(z.g*(1-z.v*vc));
   const look=unit([-entry[0],-entry[1],ahead]),p=pose(entry,add(entry,look),z.t,[0,0,z.v]);
   // The static facing mouths transport the four-frame independently of the speed
   // law. Unit longitudinal spatial velocity makes the affine parameter arclength.
   const r=geometry.advance4({chart:0,pair:0,q:entry},0,[Math.SQRT2,0,0,1],z.travel,basis4);
   if(!r.ok)throw Error('camera traversal '+k+' '+r.reason);
   const transport=x=>[0,1,2,3].map(j=>x.reduce((a,b,i)=>a+b*r.vectors[i][j],0));
   p.state=r.state;p.U=transport(p.U);p.E=p.E.map(transport);p.coordinateTime=z.t+r.time-Math.SQRT2*z.travel;
   p.properTime=(k-303)/fps;
   return {p,gapLab,ahead};
 }
'''+s[j:]
s=s.replace('vc*(accelT-P)','vc*(accelT-clockReference)')
i=s.index('    t=animation(tkeys');j=s.index('  view(p,fov',i)
s=s[:i]+'''    const z=trajectory(k);t=z.t;
    settings.rayMix=ramp(k,397,428);settings.rayMode=Number(k>=397);
    if(k<launch){p=approach(k,t);p.properTime=(k-303)/fps;fov=mix(66,91,ramp(k,443,686));}
    else{
     const track=followLoop(k,z);p=track.p;dz=track.gapLab;speed=z.v;
     fov=91-9*ramp(k,launch+20,matched);
     if(k>=matched&&(Math.abs(dz-gap)>1e-8||Math.abs(speed-vc)>1e-8))throw Error('co-moving gap '+k);
    }
  }
'''+s[j:]
i=s.index(' window.checkFormation=');j=s.index(' window.auditLanes=',i)
s=s[:i]+''' window.auditTime=()=>{
   setScene(def);loaded='';window.lastStaged=false;
   const four=PortalMotion.boost(U0,loop.velocity),g=four[0],samples=[];
   for(const k of [launch,matched,1080,1150,N-1]){
    const path=trajectory(k),track=followLoop(k,path);
    const hitT=path.t+path.v*track.gapLab/(1-path.v*vc);
    const r=geometry.advance4({chart:0,pair:0,q:loop.position},0,four,hitT/g,[]);
    if(!r.ok)throw Error('clock propagation '+k);
    samples.push({k,cameraChart:track.p.state.chart,clockChart:r.state.chart,lab:path.t,proper:track.p.properTime,
      rate:path.g,v:path.v,gap:track.ahead,clockTau:hitT/g,eye:track.p.state.q,clock:r.state.q});
   }
   const a=samples[1],b=samples[samples.length-1],dt=(b.k-a.k)/fps;
   if(Math.abs(b.clockTau-a.clockTau-dt)>1e-8||Math.abs(b.proper-a.proper-dt)>1e-8||Math.abs(b.gap-a.gap)>1e-8||
      Math.abs(b.clock[2]-b.eye[2]-gamma*gamma*gap)>1e-7)throw Error('synchronization '+JSON.stringify(samples));
   for(let k=303;k<N-1;k++){const a=trajectory(k),b=trajectory(k+1),dt=b.t-a.t;if(dt<1/fps-1e-8||dt>g/fps+1e-8)throw Error('frame cadence '+k);}
   return samples;
 };
'''+s[j:];(d/'shot.js').write_text(s,'utf8')
r=(prior/'render.cjs').read_text('utf8');i=r.index('const native=process.argv.includes');j=r.index(';\nfor(const i',i)
r=r[:i]+"""const frames=process.argv.includes('--check')?[225,255,280,304,390,450,540,610,670,696,721,780,845,925,970,1012,1040,1080,1110,1150,1179]:Array.from({length:955},(_,i)=>i+225)"""+r[j:]
r=r.replace("console.log(await ev('auditLanes()'));","console.log(await ev('auditLanes()'));console.log(await ev('auditTime()'));")
(d/'render.cjs').write_text(r,'utf8')
dest=d/'delivery';dest.mkdir(exist_ok=True)
for i in range(225):
 f='f%04d.jpg'%i;os.link(prior/'delivery'/f,dest/f)
(d/'sheet.py').write_text((prior/'sheet.py').read_text('utf-8-sig').replace(prior.as_posix(),d.as_posix()),'utf8')
