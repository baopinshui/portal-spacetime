function setup(q){
 const {add,sub,mul,dot,unit}=PortalStudioCore;
 const Z=[0,0,1],cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const clamp=x=>Math.max(0,Math.min(1,x)),ease=(k,a,b)=>{const t=clamp((k-a)/(b-a));return t*t*t*(10+t*(-15+6*t));};
 const mix=(x,y,s)=>x+(y-x)*s,lerp=(x,y,s)=>add(mul(x,1-s),mul(y,s)),norm=v=>Math.hypot(...v);
 const gate=(a,c)=>({c,u:[Math.cos(a),Math.sin(a),0],n:[Math.sin(a),-Math.cos(a),0]});
 const A=gate(q.angleA,q.gateA),center=q.axis;
 const place=[.75,-4.0,.026],size=1.41,desk=p=>add(place,mul(p,size));
 const story={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
 const g=PortalPaperFilm.geometry(story.params),sc=Math.max(1,g.X/3.6);
 const cs=.08/Math.hypot(.08,1.13),sn=-1.13/Math.hypot(.08,1.13);
 const world=p=>{const a=desk(p);return [sc*(a[0]*cs-a[1]*sn),g.Y+Math.PI*g.h/2+sc*(a[0]*sn+a[1]*cs),-g.h-.032+sc*a[2]];};
 const rad=d=>d*Math.PI/180;
 const solution=window.shearSolution;
 function strainColor(v){
  return [3,2,1].map(offset=>clamp(1.5-Math.abs(4*v-offset)));
 }
 function fieldSpec(i,load){
  const n=solution.n,bank=solution.states[i],t=clamp(load)*4,j=Math.min(3,Math.floor(t));
  const lo=bank[j],hi=bank[j+1],f=t-j;
  function node(x,z){
   const k=(z*(n+1)+x)*4,at=d=>mix(lo[k+d],hi[k+d],f);
   return [at(0),at(1),at(2)];
  }
  return {n,node,peak:solution.peak,sign:i?1:-1};
 }
 const gui=document.createElement('canvas'),ctx=gui.getContext('2d',{alpha:false});
 const scratch=document.createElement('canvas'),scx=scratch.getContext('2d',{alpha:false});
 window.depthAudit={max:0,unresolved:0};
 window.showPaper=false;window.sensorShift=[0,0];
 function motion(k){
  const rise=ease(k,618,746),display=ease(k,403,498);
  const pairFocus=lerp([-.62,2.48,.85],[-.62,1.87,.73],ease(k,230,370));
  const focus=lerp(lerp(pairFocus,[-.54,2.62,1.17],display),add(A.c,mul(A.n,.575)),rise);
  const azimuth=mix(rad(-4)+rad(15)*Math.min(k,715)/715,q.angleA,rise);
  const elev=mix(rad(mix(28,29,display)),rad(73.5),rise);
  const r=mix(mix(5.8,5.42,display),3.12,rise);
  const offset=[r*Math.sin(azimuth)*Math.cos(elev),-r*Math.cos(azimuth)*Math.cos(elev),r*Math.sin(elev)];
  const eye=add(focus,offset),forward=unit(mul(offset,-1));
  return {eye,forward,fov:mix(mix(35,37,display),33,rise)};
 }
 function opticRig(k){
  const elapsed=Math.max(0,k-450);
  // Keep the arm moving into the rise to the final camera, then brake as it clears A.
  const age=elapsed<18?elapsed*elapsed/36:elapsed<195?elapsed-9:186+35*(1-Math.exp(-(elapsed-195)/35));
  const theta=q.start+age*q.rate,B=gate(theta,center);
  B.c=add(center,mul(B.u,q.arm+q.side/2));const gates=[A,B];
  function vector(v,i){const x=gates[i],y=gates[1-i];return add([0,0,v[2]],add(mul(y.u,-dot(v,x.u)),mul(y.n,-dot(v,x.n))));}
  const map=(p,i)=>add(gates[1-i].c,vector(sub(p,gates[i].c),i));
  const projected=map(q.upper,1);
  const diskAt=t=>{
    const angle=q.start+t*q.rate,u=[Math.cos(angle),Math.sin(angle),0],n=[u[1],-u[0],0];
    const d=sub(q.upper,add(center,mul(u,q.arm+q.side/2)));
    return add(A.c,add([0,0,d[2]],add(mul(A.u,-dot(d,u)),mul(A.n,-dot(d,n)))));
  };
  return {theta,dimensions:q,place,size,gates,vector,map,age,diskAt,projected,trace:[]};
 }
 function timedDistance(k,frames,h){
  const gap=.19,speed=2*h/frames,entry=254,departure=entry+frames,lead=2*gap/speed,brake=2*.17/speed;
  if(k<entry){const u=clamp((k-entry+lead)/lead);return gap*u*u;}
  if(k<=departure)return gap+(k-entry)*speed;
  const u=clamp((k-departure)/brake);return gap+2*h+.17*(2*u-u*u);
 }
 function pair(k,id){
  const h=.455,r=.78,force=ease(k,41,108)*(1-ease(k,170,200)),G=[];
  const bodies=[-2.00,.76].map((x,i)=>{
   const sign=i?1:-1,x0=x+sign*.12;
   const c=[x0,2.64-(id===2?timedDistance(k,i?144:30,h):0),h+(id===2?.244*ease(k,195,250):0)];
   const g=gate(0,[x0,2.64-h-.19,r+.027]);
   g.remoteOffset=[i?5.8:-5.8,2.0,.0];G.push(g);
   return {c,h,field:id===1?fieldSpec(i,force):null,load:force};
  });
  return {bodies,gates:G,lessonRings:id===2,dimensions:q,r,place,size};
 }
 function state(k,id){
  const s=id<=2?pair(k,id):opticRig(k);s.key=k+'-'+id;
  if(id===3&&s.age>11){
   const end=Math.max(0,s.age-9);
   for(let t=7;t<end;t+=7){const path=[];for(let j=0;j<=3;j++)path.push(s.diskAt(mix(t,Math.min(t+4,end),j/3)));s.trace.push(path);}
  }
  if(id===4){
   const d=mix(-.255,1.025,Math.max(0,(k-699)/214)),z=[0,0,-.013];s.distance=d;
   s.disks=[-1,1].map((sign,i)=>({c:add(add(A.c,mul(A.u,sign*.267)),add(mul(A.n,d),z)),radius:.18,phase:1.35+(i?(k-699)*.027:0)}));
   for(const sign of [-1,1])for(let t=.017;t<d-.182;t+=.118){
     const at=t0=>add(add(A.c,mul(A.u,sign*.267)),add(mul(A.n,t0),z));
     s.trace.push([at(t),at(Math.min(t+.067,d-.182))]);
   }
  }
  return s;
 }
 function clip(poly,dist){
  const out=[];for(let j=0;j<poly.length;j++){
   const a=poly[j],b=poly[(j+1)%poly.length],da=dist(a),db=dist(b);
   if(da>=0)out.push(a);if((da<0)!==(db<0))out.push(add(a,mul(sub(b,a),da/(da-db))));
  }return out;
 }
 function project(cam,p){
  const d=sub(p,cam.eye),r=unit(cross(cam.forward,Z)),u=cross(r,cam.forward),f=540/Math.tan(rad(cam.fov/2))/dot(d,cam.forward);
  return [960+f*dot(d,r),540-f*dot(d,u)];
 }
 function rayWindow(cam,g,exit,box){
  if(dot(sub(cam.eye,g.c),g.n)<=0)return null;
  let poly=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([i,j])=>add(g.c,add(mul(g.u,i*q.side/2),mul(Z,j*q.height/2))));
  if(exit)poly=clip(poly,p=>dot(sub(p,exit.c),exit.n));
  poly=clip(poly,p=>dot(sub(p,cam.eye),cam.forward)-.001);if(!poly.length)return null;
  const pix=poly.map(p=>project(cam,p)),xs=pix.map(p=>p[0]),ys=pix.map(p=>p[1]);
  const b=[Math.max(box[0],Math.min(...xs)),Math.max(box[1],Math.min(...ys)),Math.min(box[2],Math.max(...xs)),Math.min(box[3],Math.max(...ys))];
  return b[2]-b[0]>.35&&b[3]-b[1]>.35?b:null;
 }
 function setCam(cam){window.filmCamera={eye:world(cam.eye),target:world(add(cam.eye,cam.forward)),fov:cam.fov};}
 function drawScene(k,id,W){
  const s=window.tabletopRig=state(k,id),cam=motion(k),H=W*9/16;
  function virtual(i,view,n,pos,skip,last){
   setCam(view);window.exitCut=[...n,-dot(n,desk(pos))];window.skipMouth=skip;window.copyMouth=i;window.lastPass=last;PortalPaperRender.frame(W,H,story);
  }
  if(id===2){
   for(let i=0;i<2;i++){const g=s.gates[i],remote=add(g.c,g.remoteOffset);
    virtual(i,{eye:add(cam.eye,g.remoteOffset),forward:cam.forward,fov:cam.fov},mul(g.n,-1),remote,21+i,true);}
  }else if(id>=3){
   for(let i=0;i<2;i++){const gate=s.gates[i],exit=s.gates[1-i],views=[];let v=cam,b=[0,0,1920,1080];
    while((b=rayWindow(v,gate,views.length?exit:null,b))&&views.length<14){v={eye:s.map(v.eye,i),forward:s.vector(v.forward,i),fov:cam.fov};views.push(v);}
    window.depthAudit.max=Math.max(window.depthAudit.max,views.length);if(b&&views.length===14)window.depthAudit.unresolved++;
    for(let d=views.length-1;d>=0;d--)virtual(i,views[d],exit.n,exit.c,21+(1-i),d===views.length-1);
   }
  }
  window.skipMouth=0;window.copyMouth=null;window.lastPass=false;window.exitCut=null;setCam(cam);
  return {s,cam,image:PortalPaperRender.frame(W,H,story)};
 }
 function line(points,color,width,progress=1){
  let length=0;const parts=[];for(let j=1;j<points.length;j++){const a=points[j-1],b=points[j],l=Math.hypot(b[0]-a[0],b[1]-a[1]);parts.push(l);length+=l;}
  let remaining=length*clamp(progress);if(remaining<.1)return;
  ctx.beginPath();ctx.moveTo(...points[0]);for(let j=0;j<parts.length;j++){const t=Math.min(1,remaining/parts[j]);ctx.lineTo(mix(points[j][0],points[j+1][0],t),mix(points[j][1],points[j+1][1],t));remaining-=parts[j];if(remaining<=0)break;}
  ctx.lineCap='round';ctx.lineJoin='round';ctx.strokeStyle='rgba(18,35,37,.83)';ctx.lineWidth=width+3;ctx.stroke();ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
 }
 function mark(p,ok,height,t){
  const [x,y]=p,h=height,at=(a,b)=>[x+a*h,y+b*h];
  if(ok)line([at(-.44,.02),at(-.13,.34),at(.45,-.40)],'#95e555',7,t);
  else {line([at(-.36,-.34),at(.36,.34)],'#ff5354',7,Math.min(1,1.85*t));line([at(.35,-.35),at(-.35,.35)],'#ff5354',7,clamp((t-.36)/.64));}
 }
 function math(text,x,y,sz,col,italic=false){
  ctx.font=(italic?'italic ':'')+sz+'px "Cambria Math",Cambria,Georgia,serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.lineJoin='round';ctx.strokeStyle='rgba(16,31,34,.85)';ctx.lineWidth=4.1;ctx.strokeText(text,x,y);ctx.fillStyle=col;ctx.fillText(text,x,y);
 }
 function arrows(k,cam,s){
  const force=s.bodies[0].load;if(force<.002)return;
  ctx.save();ctx.globalAlpha*=force;
  s.bodies.forEach((body,i)=>{
   const {n,sign,node}=body.field,x=n/4,z=n,displacement=node(x,z);
   const contact=add(body.c,[sign*body.h*(2*(x/n+displacement[0])-1),-.06,body.h*(1+2*displacement[1])+.018]);
   const tip=project(cam,contact),tail=project(cam,add(contact,[-sign*.86*force,0,0]));
   const len=Math.hypot(tip[0]-tail[0],tip[1]-tail[1]),u=[(tip[0]-tail[0])/len,(tip[1]-tail[1])/len],v=[-u[1],u[0]];
   const shoulder=t=>[tip[0]-u[0]*24+t*v[0]*10,tip[1]-u[1]*24+t*v[1]*10];
   line([tail,tip],'#fffaf2',5);line([shoulder(-1),tip,shoulder(1)],'#fffaf2',5);
   math('F',(tail[0]+tip[0])/2,(tail[1]+tip[1])/2-42,53,'#fffaf2',true);
  });ctx.restore();
 }
 function scaleLegend(k){
  ctx.save();ctx.globalAlpha*=ease(k,16,48)*(1-ease(k,172,194));
  const x=64,y=101,width=330,height=16;
  ctx.textAlign='left';ctx.textBaseline='middle';ctx.lineWidth=4;ctx.lineJoin='round';
  ctx.strokeStyle='rgba(12,22,26,.85)';ctx.fillStyle='#fff';
  const write=(t,a,b)=>{ctx.strokeText(t,a,b);ctx.fillText(t,a,b);};
  ctx.font='bold 30px "Microsoft YaHei"';write('剪切应变',x,y-27);
  ctx.font='30px "Cambria Math"';write('|2E',x+138,y-26);
  ctx.font='italic 18px Cambria';write('xz',x+183,y-14);
  ctx.font='30px "Cambria Math"';write('|',x+202,y-26);
  const gradient=ctx.createLinearGradient(x,0,x+width,0);
  [0,.125,.375,.625,.875,1].forEach(v=>gradient.addColorStop(v,'rgb('+strainColor(v).map(t=>Math.round(t*255)).join(',')+')'));
  ctx.fillStyle='rgba(8,22,28,.82)';ctx.fillRect(x-2,y-2,width+4,height+4);
  ctx.fillStyle=gradient;ctx.fillRect(x,y,width,height);
  ctx.fillStyle='white';ctx.font='24px "Cambria Math"';ctx.textAlign='center';
  for(const value of [0,.1,.2,.3,solution.peak]){const a=x+width*value/solution.peak;ctx.fillRect(a-1,y+height,2,6);write(Number((100*value).toFixed(1))+'%',a,y+height+23);}
  ctx.restore();
 }
 function annotations(k,id,s,cam,weight){
  ctx.save();ctx.scale(gui.width/1920,gui.height/1080);ctx.globalAlpha=weight;
  if(id===1){
   scaleLegend(k);arrows(k,cam,s);
   for(const [i,b] of s.bodies.entries()){
    const p=project(cam,add(b.c,[(i?1:-1)*.68,-b.h-.02,-.22]));ctx.save();ctx.globalAlpha*=1-ease(k,171,195);mark(p,!i,91,ease(k,i?107:89,i?134:116));ctx.restore();
   }
  }else if(id===2){
   s.gates.forEach((g,i)=>{
    const count=Math.min(Math.max(k-254,0),i?144:30),p=project(cam,add(g.c,[0,0,s.r+.23]));
    math('ΔT = '+(count/60).toFixed(2)+' s',p[0],p[1],51,'#ffd15a');
    const b=s.bodies[i],m=project(cam,add(b.c,[i?.32:-.32,-b.h-.02,.10]));
    mark(m,!i,93,ease(k,254+(i?144:30),274+(i?144:30)));
   });
  }else if(id===3){
   const p=project(cam,s.projected);ctx.globalAlpha*=1-ease(k,647,677);
   mark(p,false,99,ease(k,554,585));
  }else{
   s.disks.forEach((d,i)=>{const p=project(cam,add(d.c,mul(A.u,i?.30:-.30)));mark([p[0],p[1]+40],!i,91,ease(k,i?806:782,i?838:814));});
  }
  ctx.restore();
 }
 window.renderLesson=(k,W)=>{
  const H=W*9/16;if(gui.width!==W||gui.height!==H){gui.width=scratch.width=W;gui.height=scratch.height=H;}
  let id=k<199?1:k<451?2:k<663?3:4,prev=0,amount=1;
  const transitions=[[185,208,1,2],[442,466,2,3],[672,700,3,4]];
  for(const [a,b,old,next] of transitions){if(k>=a&&k<=b){prev=old;id=next;amount=ease(k,a,b);break;}}
  if(k>=663&&k<672)id=3;
  ctx.globalAlpha=1;
  if(prev){const a=drawScene(k,prev,W);ctx.drawImage(a.image,0,0);annotations(k,prev,a.s,a.cam,1);}
  const b=drawScene(k,id,W);ctx.globalAlpha=prev?amount:1;ctx.drawImage(b.image,0,0);ctx.globalAlpha=1;
  annotations(k,id,b.s,b.cam,prev?amount:1);
  return gui.toDataURL('image/jpeg',.985).split(',')[1];
 };
}
