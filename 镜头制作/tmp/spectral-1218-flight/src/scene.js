// Horizontal drawing coordinates (X,Y)=(-z,-x). Units are metres and seconds.
const ease=x=>x<=0?0:x>=1?1:x*x*(3-2*x);
function position(t){
 const z=.36*t-.0006*t**3;
 const r=t<0?1.5+4.5*ease(-t/10):1.5+.43*ease(t/9);
 const yaw=62*ease((t+.65)/8.8),a=yaw*Math.PI/180;
 return {x:-z,y:-r,yaw,q:[r,0,z],forward:[-Math.cos(a),0,Math.sin(a)]}
}
function rad(t){return t<=-10?2:t>=-6?1:1.5+.5*Math.cos((t+10)*Math.PI/4)}
function cameraAt(t,c){const p=position(t);return {mode:'static',state:{chart:0,q:p.q,ruler:1},coordinateTime:t*c,forward:p.forward,up:[0,1,0],properTime:t+10,speed:1}}
function flight(c){
 const I=[[1,0,0],[0,1,0],[0,0,1]],flip=[[-1,0,0],[0,1,0],[0,0,-1]];
 const s=Math.sqrt(c*c-.36);
 const mouths=[{center:[0,0,0],clock:0,velocity:[0,0,0],unitC:c,basis:I,weylScale:1},
 {center:[0,0,0],clock:0,unitC:c,velocity:[0,0,.6/c],basis:flip,weylScale:.75,pulse:{period:8*s/c,amplitude:1/3,phase:90}}];
 const settings={lightSpeed:c,rayMix:0,transferEnabled:false,fov:111,colorShift:true,doppler:true,shiftDisplayLimit:2,shiftBWLimit:64,shiftTraceEnabled:false,shiftTraceLimit:4096,shiftCutoff:true,brightnessMin:.5,brightnessMax:2,timeScale:1,budget:2048,debug:0};
 const obj=(id,type,position,r,color)=>({id,name:id,type,chart:0,pair:0,position,size:[r,r,r],angles:[0,0,0],velocity:[0,0,0],color,style:1,time:0,proper:0});
 return {params:{R:2,a:.048,h:.096/Math.PI},mouths,objects:[obj('floor','plane',[0,-2.75,0],1,[1,1,1]),
 obj('l','sphere',[-4,-1.75,5],1,[.98,.64,.28]),obj('r','sphere',[-4,-1.5,-4],1.25,[.49,.81,.98]),
 obj('ref','sphere',[-6,-1.5,.45],1.25,[.72,.56,.95])],camera:cameraAt(-10,c),settings}
}
function capAdvance(g,st,T,k,hit,logE){
 const R=g.R,a=g.a,c=g.mouths[0].unitC,eta=Math.atanh(.6/c);
 const tr=Math.hypot(k[1],k[2]),u=k[1]/tr,v=k[2]/tr,s=k[3]/tr,m=a/R;
 if(!(tr>0&&s>0))return;
 const F=g.capFlow??=returnFlow(R,a,g.h,.5,eta);
 if(!F)return;
 let n=0,r,leading=0;
 const samples=[];
 if(hit.kind===2&&s>m+192*eta){
  const turns=(Math.asinh(s)-Math.asinh(m))/eta;
  n=Math.ceil(turns);r=F.N+F.extra-(n-turns);
  leading=Math.log2(tr*Math.hypot(1,m));
  // Representative exterior chords. Every endpoint here is evaluated
  // directly at its lap number. No line stands for the unshown chords.
  const at=j=>{
   const p=Math.sinh(Math.asinh(s)-j*eta),z=2**(-j),C=Math.cosh(j*eta),S=Math.sinh(j*eta);
   const d=(a-z*(a*C+T*S))/p;
   return [z*st.q[0]+d*u,z*st.q[1]+d*v,z*(T*C+a*S)-d*Math.hypot(1,p)];
  };
  const set=new Set([1,2,3,4,8,16,32,n-1]);
  for(let j=1;j<14;j++)set.add(Math.round(n*j/14));
  for(const j of [...set].sort((a,b)=>a-b)){
   if(j<=0||j>=n)continue;
   const [x,y,t]=at(j-1),[X,Y,t2]=at(j),sh=Math.sinh(eta),ch=Math.cosh(eta);
   samples.push([[-.5*(a*ch+t*sh),-.5*x,.5*(ch*t+a*sh)/c],[-a,-X,t2/c]]);
  }
 }else if(hit.kind===3&&s<=m&&m-s<F.span&&Math.hypot(st.q[0]-R*u,st.q[1]-R*v)<R*2e-5){
  let i=0,j=F.N;
  while(j-i>1){const b=(i+j)>>1;if(F.orbit[b][0]>s)i=b;else j=b}
  const x=F.orbit[i],y=F.orbit[j],f=(x[0]-s)/(x[0]-y[0]);
  if(Math.abs(st.q[2]-(x[1]+(y[1]-x[1])*f))>a*2e-5||Math.abs(T-x[2])>R*1e-5)return;
  r=F.N+F.extra-i-f;
 }else return;
 const i=16*(r-Math.floor(r)),j=Math.floor(i);
 const [s1,z,t,b]=F.phase[j].map((x,l)=>x+(i-j)*(F.phase[j+1][l]-x)),d=Math.hypot(1,s1);
 st.q=[R*u,R*v,z];
 const count=n+Math.floor(r);
 return {T:t,k:[-1,u/d,v/d,s1/d],logE:logE+leading+count+b,count,samples};
}
