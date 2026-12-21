function bindSimilarity(){
 const p=ProperPortal.setup(geometry),t=unitsEpoch;
 // Each RK stage evaluates the control polynomial at its own time. Its
 // variation is bounded by key spacing, rates and slopes, not by how
 // densely the independent exterior frame is tabulated.
 if(!p.controlSpan)p.controlSpan=Float32Array.from(p.tracks,tr=>{
  if(!tr.active)return 1e30;
  if(tr.harmonic)return 4*tr.dt;
  let span=Infinity;
  for(let i=1;i<tr.keys.length;i++){
   const k=tr.keys[i],prev=tr.keys[i-1],h=k.tau-prev.tau;
   const slope=1.875*(ProperPortal.norm(ProperPortal.sub(k.a,prev.a))+ProperPortal.norm(ProperPortal.sub(k.w,prev.w)))/h;
   span=Math.min(span,.4*h,.12/(ProperPortal.norm(k.a)+ProperPortal.norm(k.w)),Math.sqrt(.006/slope));
  }
  return span;
 });
 uniform('uControlSpan[0]','uniform1fv',p.controlSpan);
 if(!p.scaleData)p.scaleData=[new Float32Array(64),new Float32Array(64),new Float32Array(64)];
 const [a,b,d]=p.scaleData;
 if(t!==p.scaleEpoch){
  geometry.scales.forEach((s,i)=>{
   const j=4*i;
   a[j]=s.b;a[j+1]=1/s.b;a[j+2]=PortalScale.local(s,t).t-t;a[j+3]=PortalScale.common(s,t).t-t;
   const x=(s.phase+t*s.om)%(2*Math.PI),y=(s.psi+t*s.om*s.v)%(2*Math.PI);
   b[j]=s.e;b[j+1]=s.om;b[j+2]=x;b[j+3]=y;
   d[j]=s.z;d[j+1]=s.r;d[j+2]=2*Math.atan2(-s.z*Math.sin(x),1+s.z*Math.cos(x));d[j+3]=2*Math.atan2(s.z*Math.sin(y),1-s.z*Math.cos(y));
  });p.scaleEpoch=t;
 }
 uniform('uScaleMap[0]','uniform4fv',a);uniform('uPulse[0]','uniform4fv',b);uniform('uPhase[0]','uniform4fv',d);
 const ruler=frequencyRuler();
 const e=ruler>65536||ruler<1/65536?Math.min(1023,Math.floor(Math.log2(ruler))):0;
 uniform('uInverseRuler','uniform1f',2**e/ruler);
 uniform('uRulerExponent','uniform1f',-e);
}
function scaleScene(){
 const identity=[[1,0,0],[0,1,0],[0,0,1]],p={R:2,a:.09,h:.18/Math.PI};
 const object=(id,name,type,position,r,color)=>({id,name,type,chart:0,pair:0,position,size:[r,r,r],angles:[0,0,0],velocity:[0,0,0],color:sceneMath.rgb(color),style:1,time:0,proper:0});
 return {params:p,settings:{...defaultView,lightSpeed:1,timeScale:1,rayMix:0},
  mouths:[{center:[-1.85,0,0],basis:identity},{center:[2.65,0,0],basis:identity,weylScale:.5}],
  camera:{state:{chart:0,q:[0,.63,11.6]},forward:[0,-.035,-1],up:[0,1,0],speed:1.5,mode:'static',coordinateTime:0,properTime:0},
  objects:[object('floor','四象限地板','plane',[0,-2.45,0],1,'#ffffff'),object('ballA','橙色条纹球','sphere',[-3,-.7,3.2],.58,'#ffac69'),object('ballB','蓝色条纹球','sphere',[2.8,-.65,2.9],.52,'#be87ee'),object('timeB','时钟','clock',[.14,-1.7,1.2],.48,'#ffdf85')]};
}
function scaleNavigation(dt,input){
 if(camera.mode!=='static'||camera.frozen||!(dt>0))return;
 const c=lightC(),v=input.thrust||[0,0,0],rate=settings.timeScale;
 let d=Math.min(dt,.08);
 const end=settings.tour?.end;
 const remaining=end!=null&&rate>0&&!v.some(x=>x)&&camera.state.chart===0&&camera.U[0]===1&&
  (camera.state.ruler??1)===1?(end-camera.coordinateTime/c)/rate:Infinity;
 const finish=remaining>0&&remaining<=d;
 if(finish)d=remaining;
 if(input.roll)camera.look(0,0,input.roll*d);
 if(!rate&&!v.some(x=>x))return;
 const k=camera.U.map((x,j)=>rate*x+camera.speed/c*(rate||1)*v.reduce((s,a,i)=>s+a*camera.E[i][j],0));
 const r=geometry.advance4(camera.state,camera.coordinateTime,k,c*d,[camera.U,...camera.E]);
 camera._accept4(r);
 if(r.vectors.length===4){camera.U=r.vectors[0];camera.E=r.vectors.slice(1);camera.orthonormalize();}
 camera.properTime+=r.travelled*rate;
 if(finish&&r.ok&&!r.transitions)changeTimeScale(0);
}
