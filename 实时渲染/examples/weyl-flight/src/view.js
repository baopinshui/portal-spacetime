'use strict';
const $=id=>document.getElementById(id),A='#56b3ff',B='#ffbc49',C='#ff606f',L='#63f0d2',W='#f5fbff',grid='#253849';
const clip=(v,a,b)=>Math.max(a,Math.min(b,v)),fix=(v,n=2)=>(Math.abs(v)<.5/10**n?0:v).toFixed(n).replace('-','−'), pi=Math.PI;
const state={t:-2.5,c:1.5,n:13,i:6},visible=[true,true,true,true];
let orbit=.815,el=-.305,zoom=1,dx=0,dy=0,look=0,bundle=[],pending=false,next=null,active='',playing=false,base=0,stamp=0,dirty=false;
const cam=t=>{const p=position(t);return [p.x,p.y,t]},film=$('film');
const take=(c,t,n)=>c+':'+t+':'+n+($('cuts').checked?':cuts':'');
function processRays(){
 const presets={};
 onmessage=({data:{t,c,n,key,part}})=>{
  if(!presets[c]){
   const doc=flight(c),g=new PortalGeometry({...doc.params,mouths:doc.mouths});ProperPortal.validate(g);presets[c]=g;
  }
  const g=presets[c],p=position(t),rays=[];
  for(let i=part;i<n;i+=2){
   const delta=n===1?0:111*(i/(n-1)-.5),a=(p.yaw-delta)*Math.PI/180;
   let raw=[],end='延伸',leg,groups=[],turns=0;
   g.capture=(st,T,k,logE,done,hit)=>{
    const xyz=[-st.q[2],-st.q[0],T/c];
    if(done===true){
     leg.b=xyz;leg.i=hit?.i;leg.kind=hit?.kind;leg.face=hit?.face;
     raw.push(leg);return
    }
    if(done){
     const {samples,count}=done;
     groups.push({at:raw.length,count,samples,xyz});
     turns+=count;return;
    }
    leg={a:xyz,E:logE,vx:-k[3],vy:-k[1],contact:st.cutContact?.i};
   };
   g.faceStep=(u,v,chart)=>{
    if(!leg.face)return;
    const s=chart===1?-1:1;
    if(!leg.mid&&u[3]*v[3]<=0&&u[3]!==v[3]){
     const f=u[3]/(u[3]-v[3]);
     leg.mid=[u[0]+f*(v[0]-u[0]),-u[1]-f*(v[1]-u[1])];
    }
    const q=[v[0],-v[1],s*v[3]];
    if(leg.mid)(leg.right??=[]).push(q);else (leg.left??=[]).push(q);
   };
   const ans=g.advance4({chart:0,q:p.q},t*c,[-1,-Math.cos(a),0,Math.sin(a)],1e6);
   if(!ans.ok||ans.state.chart!==0||!Number.isFinite(leg?.E))end='积分未完成';
   const view=key.endsWith(':cuts')?
    {paths:raw.map(r=>[r.a,r.b,r.E,r.i,{kind:r.kind,from:r.contact}]),groups}:
    foldFlight(g,c,raw,groups);
   rays.push({i,delta,end,turns,...view});
  }
  postMessage({key,t,c,n,rays});
 };
}
const url=URL.createObjectURL(new Blob([$('core').textContent,'\n('+processRays.toString()+')();'],{type:'text/javascript'}));
const team=[new Worker(url),new Worker(url)];
let parts=0,pack=[];
for(const w of team){
 w.onerror=e=>{$('status').textContent='追迹失败';console.error(e.message,e.lineno)};
 w.onmessage=({data:d})=>{
  for(const r of d.rays)pack[r.i]=r;
  if(++parts<2)return;
  pending=false;
  if((!next||playing)&&d.key===take(state.c,d.t,state.n)){bundle=pack;active=d.key;if(playing&&!next&&state.t!==d.t){state.t=d.t;refresh()}report();paint()}
  if(next)send(next);
 }
}
function send(job){
 next=null;pending=true;parts=0;pack=[];
 team.forEach((w,part)=>w.postMessage({...job,part}));
}
function trace(){
 const {t,c,n}=state,key=take(c,t,n);
 if(key===active&&!pending&&bundle.length===n)return;
 const job={t,c,n,key};
 if(!playing){bundle=[];$('reticle').hidden=true;$('status').textContent='计算中…';$('details').replaceChildren();$('info').textContent=''}
 if(pending)next=job;else send(job);
}
const portalName=(i,n=0)=>(i?'B':'A')+(n?'['+(n>0?'+':'')+n+']':'');
function report(){
 const r=bundle[state.i];$('reticle').hidden=!$('solo').checked||!r;if(r)$('reticle').style.left=(50+50*Math.tan(r.delta*pi/180)/Math.tan(55.5*pi/180))+'%';$('which').textContent=(state.i+1)+' / '+state.n;
 if(!r)return;
 const fails=bundle.filter(x=>x.end==='积分未完成').length;
 $('status').textContent=fails?fails+' 条未完成':bundle.length+' 条 · 111°';
 $('info').textContent='视线偏角 '+(r.delta>0?'+':'')+fix(r.delta,1)+'°　'+r.paths.length+' 段'+(r.turns?' · ↻ '+r.turns.toLocaleString():'')+(r.end==='延伸'?'':' · '+r.end);
 $('details').replaceChildren();
 if(!playing)r.paths.forEach(([a,b,E,hit,m],i)=>{
  const group=r.groups.find(g=>g.at===i);
  if(group){
   const row=document.createElement('li');
   row.style.color=L;row.textContent='↻ 合并 '+group.count.toLocaleString()+' 次'+(group.samples?' · '+group.samples.length+' 段取样':' · 可查看计算切面');$('details').append(row)
  }
  const node=document.createElement('li');
  const tail=m.kind==='remote'?'远处副本':hit===undefined?'向远处':portalName(hit,m.power)+(m.kind==='rim'?' 框':'')+' '+(Math.abs(a[2]-b[2])<.00001?fix((a[2]-b[2])*1e9,2)+' ns':fix(b[2],4)+' s');
  const D=Math.abs(E)>80?'2^'+fix(-E,0):(2**(-E)).toPrecision(3);
  node.textContent=(m.from==null?'相机':portalName(m.from))+' '+fix(a[2],3)+' s ← '+tail+'　D '+D;
  if(m.kind==='face'||m.kind==='throat'){
   const q=r.paths[i+1]?.[0];
   if(q)node.title=portalName(hit,m.power)+' ('+b.map(x=>fix(x,5)).join(', ')+') ↔ '+portalName(m.to)+' ('+q.map(x=>fix(x,5)).join(', ')+')';
  }
  $('details').append(node)
 });
}
function resized(canvas){
 const w=canvas.clientWidth,h=canvas.clientHeight,d=Math.min(2,devicePixelRatio);
 if(canvas.width!==Math.round(w*d)||canvas.height!==Math.round(h*d)){canvas.width=Math.round(w*d);canvas.height=Math.round(h*d)}
 const ctx=canvas.getContext('2d');ctx.setTransform(d,0,0,d,0,0);ctx.clearRect(0,0,w,h);ctx.lineJoin=ctx.lineCap='round';return [ctx,w,h]
}
function kit(ctx,P){
 function line(a,b,col,width=1,alpha=1,dash=[],arrow=false){
  const [x,y]=P(a),[u,v]=P(b);ctx.globalAlpha=alpha;ctx.strokeStyle=col;ctx.lineWidth=width;ctx.setLineDash(dash);ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.stroke();ctx.setLineDash([]);
  if(arrow){const d=Math.atan2(v-y,u-x),l=arrow===true?6:arrow;ctx.beginPath();ctx.moveTo(u-l*Math.cos(d-.5),v-l*Math.sin(d-.5));ctx.lineTo(u,v);ctx.lineTo(u-l*Math.cos(d+.5),v-l*Math.sin(d+.5));ctx.stroke()}
  ctx.globalAlpha=1
 }
 function poly(ps,col,alpha=1,border='',w=1){
  ctx.globalAlpha=alpha;ctx.fillStyle=col;ctx.beginPath();ps.forEach((p,i)=>{const [x,y]=P(p);i===0?ctx.moveTo(x,y):ctx.lineTo(x,y)});ctx.closePath();ctx.fill();if(border){ctx.lineWidth=w;ctx.strokeStyle=border;ctx.stroke()}ctx.globalAlpha=1
 }
 function dot(p,col,r,edge='#071421',width=1.5){
  const [x,y]=P(p);ctx.beginPath();ctx.arc(x,y,r,0,pi*2);ctx.fillStyle=col;ctx.fill();if(edge){ctx.lineWidth=width;ctx.strokeStyle=edge;ctx.stroke()}
 }
 function label(p,txt,col='#95adc2',x=0,y=0,size=12,align='center'){
  const [u,v]=P(p);ctx.font='500 '+size+'px Consolas,"Microsoft YaHei"';ctx.textAlign=align;ctx.textBaseline='middle';ctx.lineWidth=4;ctx.strokeStyle='#091320';ctx.strokeText(txt,u+x,v+y);ctx.fillStyle=col;ctx.fillText(txt,u+x,v+y)
 }
 return {line,poly,dot,label}
}
let allEvents=false,H=7,T=10;
function cut(a,b){
 let l=0,h=1;
 for(let j=0;j<3;j++){
  const d=b[j]-a[j],s=j===2?T:H;
  if(Math.abs(d)<1e-12){if(Math.abs(a[j])>s+1e-6)return;continue}
  let x=(-s-a[j])/d,y=(s-a[j])/d;
  l=Math.max(l,Math.min(x,y));h=Math.min(h,Math.max(x,y));if(l>=h)return
 }
 return [mix(a,b,l),mix(a,b,h)]
}
const mix=(a,b,t)=>a.map((x,i)=>x+(b[i]-x)*t);
const inBox=p=>p&&p.every((x,j)=>Math.abs(x)<=(j===2?T:H));
function drawSheets({poly,line,label},top){
 const c=state.c,eta=Math.atanh(.6/c),gamma=Math.cosh(eta);
 if($('cuts').checked){
  // Same side walls and end caps as PassageWalk.hit, clipped to the plot.
  for(const i of [0,1]){
   if(!visible[i])continue;
   const b=i?.5:1,boost=i?gamma:1,color=i?B:A,h=.048*b,rad=2*b;
   const first=Math.max(-T,boost*(-3.5*b+i*.6*h/(c*c)));
   const turn=i*.6*boost*h/(c*c),last=Math.min(T,(H-h*Math.exp(-i*eta))/c);
   const foot=t=>-i*.6*t-h/boost,cap=t=>-c*t-h*Math.exp(-i*eta);
   for(const d of [-rad,rad]){
    const a=[foot(first),d,first],p=[foot(turn),d,turn],q=[cap(last),d,last],b=[foot(last),d,last];
    const far=[-H,d,Math.min(T,(H-h/boost)/.6)],end=[i?foot(far[2]):foot(T),d,i?far[2]:T];
    const side=[p,q,[-H,d,end[2]],end];
    poly(side,color,.065);
    for(const [v,w] of [[a,p],[p,q],[p,b],[q,side[2]],[side[2],end],[b,end]])line(v,w,color,1.1,.7,[4,4]);
   }
   for(const [l,r,f] of [[first,turn,foot],[turn,last,cap]]){
    const edge=d=>[[f(l),d,l],[f(r),d,r]];
    poly([...edge(-rad),...edge(rad).reverse()],color,.092);
    for(let j=0;j<=5;j++){
     const u=l+(r-l)*j/5;line([f(u),-rad,u],[f(u),rad,u],color,1,.48,[4,4]);
    }
   }
  }
  return;
 }
 if(!visible[3])return;
 const shown=new Set();
 for(const r of bundle){
  if($('solo').checked&&r.i!==state.i)continue;
  for(const [,b,,i,m] of r.paths){
   if(!m.power||!visible[i]||!inBox(b))continue;
   const level=i+m.power;
   if(level===0||level===1||shown.has(level))continue;
   shown.add(level);
   const color=i?B:A,v=c*Math.tanh(level*eta),radius=Math.min(H,2**(1-level));
   const lim=Math.min(T,H/Math.abs(v));
   const lo=Math.max(-lim,-12/gamma*Math.cosh(level*eta)*2**(-level));
   const point=(t,d)=>[-v*t,d*radius,t];
   const pts=[point(lo,-1),point(lo,1),point(lim,1),point(lim,-1)];
   if(!top)poly(pts,color,.073);
   pts.forEach((p,j)=>line(p,pts[(j+1)%4],color,1.25,.72,[5,4]));
   if(!top)for(let j=1;j<7;j++){
    const u=lo+(lim-lo)*j/7;line(point(u,-1),point(u,1),color,.88,.35,[4,5]);
   }
   label(point(lim,1),portalName(i,m.power),color,0,-10,11);
  }
 }
}
let pickRays=[],pickCam=[];
function draw(){
 dirty=false;
 const [ctx,w,h]=resized($('space')),co=Math.cos(orbit),si=Math.sin(orbit),ce=Math.cos(el),se=Math.sin(el);
 // Fit the widest horizontal and vertical projections once for all angles.
 // Only the viewport and explicit zoom change the orthographic scale.
 const ts=.70,spanXY=14*Math.SQRT2,spanXYZ=Math.hypot(spanXY,20*ts);
 const k=zoom*Math.min((w-110)/spanXY,(h-76)/spanXYZ),cx=w/2+dx,cy=h/2+dy+8;
 H=7;T=10;
 if(allEvents)for(const r of bundle){
  if($('solo').checked&&r.i!==state.i)continue;
  const include=([x,y,t])=>{H=Math.max(H,Math.abs(x),Math.abs(y));T=Math.max(T,Math.abs(t))};
  for(const g of r.groups)if(g.xyz)include(g.xyz);
  r.paths.forEach(([a,b,,hit])=>{include(a);if(b&&hit!==undefined)include(b)});
 }
 H=7*Math.ceil(H/7);T=10*Math.ceil(T/10);
 const P=([x,y,t])=>[cx+k*7/H*(co*x-si*y),cy-k*(ce*ts*t*10/T+se*(si*x+co*y)*7/H)];
 const {line,poly,dot,label}=kit(ctx,P),t=state.t,pt=cam(t);
 pickRays=[];pickCam=[];
 const square=z=>[[-H,-H,z],[H,-H,z],[H,H,z],[-H,H,z]];
 const top=el>1.569;
 const baseZ=-T;
 poly(square(baseZ),'#112333',.52);
 for(let i=-7;i<=7;i++){
  const c=i===0?'#46647b':grid,j=i*H/7;
  line([j,-H,baseZ],[j,H,baseZ],c,.9);line([-H,j,baseZ],[H,j,baseZ],c,.9);
  if(i%3===0){label([j,-H,baseZ],j,'#7490a9',0,13,11);if(look!==2&&i!==-6)label([H,j,baseZ],j,'#7490a9',14,4,11)}
 }
 label([H,-H,baseZ],'x / m','#a0b8cd',8,19);if(look!==2)label([H,H,baseZ],'y / m','#a0b8cd',-9,-16);
 if(!top){
  const near=[...square(0)].sort((a,b)=>P(a)[0]-P(b)[0])[0];
  for(const p of square(0))line([p[0],p[1],-T],[p[0],p[1],T],'#415970',.9,.68,[4,5]);
  const ax=z=>[near[0],near[1],z];
  line(ax(-T),ax(T),'#7e97ad',1.3,.98,[],7);label(ax(T),'t / s','#b8cee1',0,-16);
  for(let z=-T;z<=T;z+=T/5)label(ax(z),z,'#8ba4bb',-10,0,11,'right');
  for(const z of [0,T])square(z).forEach((p,i,a)=>line(p,a[(i+1)%4],'#375064',.75,.66,[4,5]));
 }
 if($('slice').checked&&!top){
  poly(square(t),'#527ea4',.094);
  square(t).forEach((p,i,a)=>line(p,a[(i+1)%4],'#88bcdc',.95,.55,[4,4]));
  const q=square(t).sort((a,b)=>P(b)[0]-P(a)[0])[0];label(q,'t = '+fix(t),'#cee9ff',6,-10,12)
 }
 const mouth=(i,u,d)=>i?[-.6*u,d*rad(u),u]:[0,2*d,u];
 for(const i of [0,1]){
  if(!visible[i])continue;const color=i?B:A,M=(u,d)=>mouth(i,u,d);
  const edge=d=>Array.from({length:121},(_,j)=>M(j/6-10,d));
  const points=[...edge(1),...edge(-1).reverse()];
  if(!top)poly(points,color,.135);
  if(T>10)for(const j of [1,-1]){
   const lim=i?Math.min(T,H/.6):T;
   if(lim>10){
    const side=d=>[M(10*j,d),M(j*lim,d)];
    if(!top)poly([...side(-1),...side(1).reverse()],color,.085);
    for(const d of [-1,0,1])line(...side(d),color,1.1,.58,[5,5]);
   }
  }
  if(!top)for(let u=-10;u<=10;u++)line(M(u,-1),M(u,1),color,1,u===0?.72:u%5===0?.55:.26);
  for(const d of [1,-1,0]){
   const ar=edge(d);for(let j=1;j<ar.length;j++)line(ar[j-1],ar[j],color,d?1.75:1,d?top?.33:.88:.27)
  }
  if(!top&&H<=14&&T<=30)label(M(10,1),i?'B · 黄门':'A · 蓝门',color,0,-14,13);
 }
 drawSheets({poly,line,label},top);
 if(visible[2]){
  let prev=cam(-10);for(let j=0;j<=300;j++){
    const u=j/15-10,p=cam(u);line(prev,p,C,2.7,u<=t?1:.54);prev=p;pickCam.push([...P(p),u])
  }
  for(let u=-10;u<=10;u+=2)dot(cam(u),C,2.5,'#190b15',1);
  if(!top&&H<=14&&T<=30)label(cam(10),'相机',C,4,-15,13);
 }
 for(let i=0;i<=1;i++)if(visible[i]){
  const a=mouth(i,t,-1),b=mouth(i,t,1),color=i?B:A;
  line(a,b,'#08121f',6);line(a,b,color,3.3);dot(a,color,4);dot(b,color,4);
  if(top)label(b,i?'B':'A',color,i?12:-12,-8)
 }
 if(visible[3]){
  const show=(r,sel)=>{
   if(!r||(!sel&&$('solo').checked))return;
   for(const g of r.groups){
    if(!g.samples)continue;
    for(const [a,b] of g.samples){
     const part=cut(a,b);
     if(part)line(...part,sel?W:L,sel?1.6:1,sel?.56:.17);
    }
    if(sel&&g.xyz.every((x,i)=>Math.abs(x)<=(i===2?T:H))){
     dot(g.xyz,L,3.4);
     label(g.xyz,'↻ '+g.count.toLocaleString(),L,12,-13,12,'left')
    }
   }
   const col=sel?W:L,alpha=sel?1:Math.min(.78,2.4/Math.sqrt(state.n));
   r.paths.forEach(([a,b,,hit,m],j)=>{
    const prev=j&&!r.paths[j-1][4].gap&&(r.groups.find(g=>g.at===j)?.xyz||r.paths[j-1][1]);
    if(prev&&$('links').checked){
     const jump=cut(prev,a);if(jump)line(...jump,'#c3accd',sel?1.55:.92,sel?.95:.45,[4,5]);
    }
    const first=m.front?.at(-1)||a;
    const range=4*(H+Math.abs(first[0])+Math.abs(first[1]));
    const last=b||first.map((v,i)=>v+m.dir[i]*range);
    const points=[a,...(m.front||[]),...(m.rear||[]),last];
    for(let k=1;k<points.length;k++){
     const part=cut(points[k-1],points[k]);if(!part)continue;
     const [v,u]=part,aa=P(v),bb=P(u),len=Math.hypot(aa[0]-bb[0],aa[1]-bb[1]);
     pickRays.push([aa,bb,r.i]);
     line(v,u,col,sel?2.05:1.19,alpha);
     if(len>54&&(sel||state.n<=21))line(mix(v,u,.62),mix(v,u,.52),col,sel?1.65:1.1,alpha,[],sel?7:5);
    }
    if(j&&inBox(a))dot(a,sel?(m.from?B:A):col,sel?4.3:2.35,sel?W:'#122d32',1);
    if(hit!==undefined&&inBox(b))dot(b,'#0c1823',sel?4.3:2.35,sel?(hit?B:A):col,sel?2:1.2);
   });
  };
  for(const r of bundle)if(r.i!==state.i)show(r,false);show(bundle[state.i],true)
 }
 if(visible[2]){
  const a=position(t).yaw*pi/180,to=[pt[0]-Math.sin(a)*1.22,pt[1]+Math.cos(a)*1.22,t];
  line(pt,to,'#06101c',5,1,[],10);line(pt,to,W,2.3,1,[],9);dot(pt,C,6.3,W,2)
 }
 plan();
}
function plan(){
 const [ctx,w,h]=resized($('map')),s=Math.min((w-38)/14,(h-20)/9.1),P=([x,y])=>[w/2+x*s,h/2-(y+1.8)*s],{dot,label,line,poly}=kit(ctx,P),t=state.t,p=cam(t),yaw=position(t).yaw;
 for(let i=-7;i<=7;i++)line([i,-7],[i,4],grid,.6,.64);
 for(let i=-7;i<=4;i++)line([-10,i],[10,i],i===0?'#405972':grid,.65);
 const tip=(a,d)=>[p[0]-d*Math.sin(a*pi/180),p[1]+d*Math.cos(a*pi/180)];
 poly([p,tip(yaw-55.5,14),tip(yaw+55.5,14)],'#a6c7d8',.077);
 for(const u of [-55.5,55.5])line(p,tip(yaw+u,14),'#b1cfe6',1,.37,[3,4]);
 for(let j=1;j<=120;j++)line(cam((j-1)/6-10),cam(j/6-10),C,1.75,.86);
 for(const i of [0,1]){
  const x=i?-.6*t:0,y=i?rad(t):2,q=i?B:A;
  line([x,-y],[x,y],q,i?3:4);
  label([x,y],i?'B':'A',q,(i?1:-1)*11,-1,12)
 }
 line(p,tip(yaw,1.55),W,1.95,1,[],6);dot(p,C,4,W,1.4)
}
function paint(){if(!dirty){dirty=true;requestAnimationFrame(draw)}}


function refresh(){
 const {t,c}=state,p=position(t);
 $('timeline').value=t;if(document.activeElement!==$('time'))$('time').value=t.toFixed(3).replace(/0$/,'');
 $('now').textContent='t = '+fix(t)+' s';
 $('phase').textContent=t===0?'共面 · 离轴 1.50 m':t< -6?'黄门缩小':t<0?'两门靠近':'两门分离';
 $('gap').textContent='间距 '+fix(Math.abs(t*.6))+' m';
 $('radius').textContent=fix(rad(t))+' m';
 $('eye').textContent=fix(p.x)+', '+fix(p.y);
 $('index').max=state.n;$('index').value=state.i+1;$('which').textContent=(state.i+1)+' / '+state.n;
 paint();trace();
}
function halt(){
 playing=false;film.pause();$('play').textContent='▶';report();
}
function setT(v){
 halt();state.t=clip(+v||0,-10,10);seek();refresh();
}
function seek(){
 if(film.readyState&&Math.abs(film.currentTime-(state.t+10))>.0005)film.currentTime=(Math.round(60*state.t)+600+.25)/60;
}
function light(c){
 halt();state.c=c;$('offline').hidden=true;
 film.src=c===299792458?'真实光速_299792458米每秒.mp4':'低光速_1.5米每秒.mp4';
 document.querySelectorAll('[data-c]').forEach(b=>b.classList.toggle('on',+b.dataset.c===c));refresh()
}
film.onloadedmetadata=seek;film.onerror=()=>{$('offline').hidden=false};
function toggle(){
 if(playing){setT(film.readyState?film.currentTime-10:state.t);return}
 if(state.t>=9.9999)setT(-10);
 base=state.t;stamp=performance.now();playing=true;$('play').textContent='Ⅱ';film.playbackRate=+$('speed').value;
 if(!film.error)film.play().catch(()=>{});
 function loop(ts){
  if(!playing)return;
  const v=film.error||film.paused?base+(ts-stamp)*.001*+$('speed').value:film.currentTime-10;
  if(v>=10||film.ended){setT(10);return}
  if(!pending&&v!==state.t)send({t:v,c:state.c,n:state.n,key:take(state.c,v,state.n)})
  requestAnimationFrame(loop)
 }
 requestAnimationFrame(loop)
}
function pick(i){
 state.i=clip(i,0,state.n-1);$('index').value=state.i+1;report();paint()
}
function number(n){
 n=clip(Math.round(+n)||1,1,256);$('count').value=n;$('n').value=n;state.n=n;state.i=Math.floor(n/2);refresh()
}
function size(x){zoom=clip(x,.35,12);paint()}
function selectView(j){
 look=j;orbit=[.815,0,0][j];el=[-.305,pi/2,0][j];zoom=1;dx=dy=0;
 Array.from($('looks').children).forEach((b,i)=>b.classList.toggle('on',i===j));paint()
}
for(let t=-10;t<=10;t+=2){
 const b=document.createElement('button');b.textContent=fix(t,0);b.style.left=(t+10)*5+'%';if(t%4===0&&t)b.className='hidePhone';b.onclick=()=>setT(t);$('ticks').append(b)
}
$('time').onchange=e=>{setT(e.target.value);e.target.value=state.t.toFixed(3)};
$('time').onkeydown=e=>{if(e.key==='Enter')e.target.blur()};
$('timeline').oninput=e=>setT(e.target.value);
$('prev').onclick=()=>setT((Math.round(60*state.t)-1)/60);$('next').onclick=()=>setT((Math.round(60*state.t)+1)/60);
$('speed').onchange=e=>{base=state.t;stamp=performance.now();film.playbackRate=+e.target.value};
$('play').onclick=toggle;$('help').onclick=()=>{halt();$('guide').showModal()};
$('index').oninput=e=>pick(+e.target.value-1);$('n').onchange=e=>number(e.target.value);$('count').oninput=e=>number(e.target.value);
for(const b of ['slice','links','solo'])$(b).onchange=()=>{report();paint()};
$('cuts').onchange=()=>{halt();$('fit').textContent=$('cuts').checked?'显示全部换片':'显示全部门面事件';refresh()};
Array.from($('looks').children).forEach((b,i)=>b.onclick=()=>selectView(i));
document.querySelectorAll('[data-c]').forEach(b=>b.onclick=()=>light(+b.dataset.c));
document.querySelectorAll('.keys button').forEach((b,i)=>b.onclick=()=>{visible[i]=!visible[i];b.classList.toggle('hide',!visible[i]);paint()});
$('fit').onclick=()=>{allEvents=!allEvents;$('fit').classList.toggle('on',allEvents);zoom=1;dx=dy=0;paint()};
$('minus').onclick=()=>size(zoom/1.2);$('plus').onclick=()=>size(zoom*1.2);$('home').onclick=()=>{if(allEvents)$('fit').click();selectView(0)};
const videoBox=film.parentElement;film.onclick=$('expand').onclick=()=>videoBox.classList.toggle('bigger');
document.onkeydown=e=>{
 if(e.key==='Escape')videoBox.classList.remove('bigger');
 if($('guide').open||/INPUT|SELECT/.test(e.target.tagName))return;
 if(e.code==='Space'){e.preventDefault();toggle()}
 if(e.key==='ArrowLeft')$('prev').click();if(e.key==='ArrowRight')$('next').click()
}
const space=$('space');let drag=null;
space.oncontextmenu=e=>e.preventDefault();
space.onwheel=e=>{e.preventDefault();size(zoom*Math.exp(-e.deltaY*.001))};
space.onpointerdown=e=>{space.setPointerCapture(e.pointerId);drag=[e.offsetX,e.offsetY,orbit,el,dx,dy,e.button===2||e.shiftKey]};
space.onpointermove=e=>{
 if(!drag)return;
 const u=e.offsetX-drag[0],v=e.offsetY-drag[1];if(Math.hypot(u,v)<3)return;
 if(drag[6]){dx=drag[4]+u;dy=drag[5]+v}
 else{orbit=drag[2]+u*.008;el=clip(drag[3]+v*.006,-1.4,pi/2);look=0;Array.from($('looks').children).forEach((b,j)=>b.classList.toggle('on',!j))}
 paint()
};
space.onpointercancel=()=>drag=null;
space.onpointerup=e=>{
 if(!drag)return;
 const x=e.offsetX,y=e.offsetY,click=Math.hypot(x-drag[0],y-drag[1])<4;drag=null;if(!click)return;
 let best=12,when;
 for(const [u,v,t] of pickCam){const d=Math.hypot(u-x,v-y);if(d<best){best=d;when=t}}
 if(when!==undefined){setT(when);return}
 let id=-1;
 for(const [[u,v],[p,q],i] of pickRays){
  const a=p-u,b=q-v,t=clip(((x-u)*a+(y-v)*b)/(a*a+b*b||1),0,1);
  const d=Math.hypot(u+t*a-x,v+t*b-y);if(d<best){best=d;id=i}
 }
 if(id>=0)pick(id)
};
new ResizeObserver(paint).observe(space);
light(1.5);

