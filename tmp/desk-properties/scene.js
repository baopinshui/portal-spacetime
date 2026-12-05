// The overlays and the HTML desk share this table-local camera and perspective.
(() => {
const out=document.createElement("canvas");out.width=1920;out.height=1080;
const g=out.getContext("2d",{alpha:false});
const add=(a,b)=>a.map((v,j)=>v+b[j]),sub=(a,b)=>a.map((v,j)=>v-b[j]),mul=(a,s)=>a.map(v=>v*s),dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>mul(a,1/Math.hypot(...a));
const lerp=(a,b,u)=>a+(b-a)*u,mix=(a,b,u)=>add(mul(a,1-u),mul(b,u));
const smooth=(a,b,x)=>{const t=Math.min(1,Math.max(0,(x-a)/(b-a)));return t*t*(3-2*t)};
const pi=Math.PI,tau=2*pi,rad=pi/180,Z=[0,0,1],seq=(n,a,b)=>Array.from({length:n},(_,i)=>lerp(a,b,i/(n-1))),S=seq(31,-1,1),A=seq(121,0,tau);
const rot=(p,a)=>[p[0]*Math.cos(a)-p[1]*Math.sin(a),p[0]*Math.sin(a)+p[1]*Math.cos(a),p[2]];
const focus=[0,1.2,1.5],home=[[-2.55,.55,1.98],[2.55,1.65,1.98]];
const color={line:'#ffffff',ring:'#ffc66a',blue:'#59c6ff',yes:'#9ae7a8',no:'#ff776e'};
window.drawProperties=function(n){
 const f=4339+n,t=n/60;
 const az=(-4+2.15*716/60+.64*t+(2.15-.64)*1.8*(1-Math.exp(-t/1.8)))*rad;
 const eye=add(focus,[13.348*Math.sin(az),-13.348*Math.cos(az),5.546]);
 const F=unit(sub(focus,eye)),R=unit(cross(F,Z)),U=cross(R,F),fl=540/Math.tan(18.5*rad);
 const project=p=>{const d=sub(p,eye),k=fl/dot(d,F);return [960+k*dot(d,R),540-k*dot(d,U)]};
 const poly=(ps,col,width=2,alpha=1,close=false)=>{if(alpha<=.001)return;g.save();g.strokeStyle=col;g.globalAlpha=alpha;g.lineWidth=width;g.lineJoin='round';g.lineCap='round';g.beginPath();ps.forEach((p,i)=>{const q=project(p);i?g.lineTo(...q):g.moveTo(...q)});if(close)g.closePath();g.stroke();g.restore()};
 function plate(e,target,w,h){window.introCam={eye:e,target};return portalEmbedding.renderFrame(0,w,h)}
 g.drawImage(plate(eye,focus,1920,1080),0,0);
 const intro=smooth(4360,4499,f), comparison=smooth(4515,4592,f)*(1-smooth(6090,6154,f));
 const side=smooth(4480,4600,f)*(1-smooth(4945,5040,f));
 const front=smooth(4945,5040,f)*(1-smooth(6080,6165,f));
 const inside=smooth(4990,5065,f)*(1-smooth(5575,5650,f));
 const disk=smooth(5575,5650,f)*(1-smooth(6095,6160,f));
 const symmetry=smooth(6110,6205,f);
 const trackBoost=smooth(6760,6800,f)*(1-smooth(6897,6965,f));
 const orient=smooth(6685,6755,f), slide=smooth(6613,6670,f);
 const independent=smooth(6897,7080,f),ind2=smooth(7020,7210,f);
 const mid=[0,1.1,1.98],spin=.42*orient;
 const c=home.map((h,i)=>{
   const initial=mix(h,add(focus,add(mul(R,i?2.90:-2.90),[0,0,.48])),intro);
   const pair=add(add(mid,rot(sub(initial,mid),spin)),mul(R,.55*slide));
   return add(pair,add(mul(R,i?-.40*ind2:-.48*independent),[0,i?.90*ind2:-.5*independent,i?.42*ind2:.23*independent]));
 });
 const bases=c.map((p,i)=>{
   const a0=(i?-27:30)*rad, facing=az+(i?-.14:.14);
   let a=lerp(a0,Math.atan2(eye[1]-p[1],eye[0]-p[0])+pi-.026,side);
   a=lerp(a,facing+((i?-.28:(.35+.96*Math.sin(pi*smooth(5625,5945,f))))*disk),front);
   a+=spin+(i?-1.10*ind2:.83*independent);
   return a;
 });
 const axes=bases.map(a=>[Math.cos(a),Math.sin(a),0]),normals=axes.map(h=>cross(Z,h));
 const point=(i,x,y,z)=>add(c[i],add(mul(axes[i],x),add(mul(normals[i],y),mul(Z,z))));
 const circles=c.map((_,i)=>A.map(a=>point(i,1.27*Math.cos(a),0,1.27*Math.sin(a))));
 function worldGrid(){
    const width=5.2,step=.68*(1-.40*trackBoost),travel=Math.max(0,(f-6760)/60)*1.6;
    const uc=[0,1.2,.10];const at=(x,y)=>add(uc,add(mul(R,x),mul([-R[1],R[0],0],y)));
    for(let k=-15;k<=15;k++){let x=k*step-(travel%step);if(Math.abs(x)>=width)continue;poly([at(x,-2.3),at(x,2.3)],color.line,1.35,.69*trackBoost*(1-smooth(4.65,width,Math.abs(x))));}
    for(const y of seq(8,-2.3,2.3))poly([at(-width,y),at(width,y)],color.line,1,.56*trackBoost);
 }
 worldGrid();
 for(const i of [1,0]){
   const cube=(1-disk)*(1-.64*symmetry)*(1-.7*trackBoost);
   const warp=side*(i===1?1:0)*smooth(4540,4640,f);
   // Retain the near and far grid layers around the aperture.
   const layers=[[],[]],gsize=1.55;
   for(const a of [-1,-.5,0,.5,1])for(const b of [-1,-.5,0,.5,1])for(let ax=0;ax<3;ax++){
    for(const sign of [-1,1]){
     let coords=seq(warp>.001?13:2,sign<0?-1:0,sign<0?0:1).map(v=>ax===0?[v,a,b]:ax===1?[a,v,b]:[a,b,v]);
     let midY=(coords[0][1]+coords.at(-1)[1])*.5;
     let pts=coords.map(([x,y,z])=>{let bend=Math.exp(-2*z*z)*Math.exp(-.68*(y*y+x*x));return point(i,gsize*x*(1-.43*warp*bend),gsize*y*(1-.53*warp*bend),gsize*z*(1+.19*warp*Math.exp(-2*(x*x+y*y))));});
     layers[Number(midY*dot(sub(eye,c[i]),normals[i])>0)].push(pts);
    }
   }
   const layer=(k)=>{if(cube>.005)for(const ps of layers[k])poly(ps,color.line,1.25,cube*(k?.51:.39))};
   layer(0);
   const sphere=i===1?disk:0,faceWeight=1-sphere;
   if(faceWeight>.002){
     g.save();g.beginPath();circles[i].forEach((p,j)=>j?g.lineTo(...project(p)):g.moveTo(...project(p)));g.closePath();g.clip();g.globalAlpha=faceWeight;
     const va=pi+bases[1-i]-bases[i],warpView=p=>add(c[1-i],rot(sub(p,c[i]),va));
     g.drawImage(plate(warpView(eye),warpView(focus),640,360),0,0,1920,1080);g.restore();
     poly(circles[i],f<4470?'#fcefe4':color.ring,lerp(2,3,intro),faceWeight,true);
   }
   if(inside>.002){
     for(let k=0;k<4;k++){
       let theta=k*pi/4;let pts=S.map(v=>{let a=theta+(i===1?.95*(1-v*v):0);return point(i,v*1.16*Math.cos(a),0,v*1.16*Math.sin(a))});
       poly(pts,color.blue,3.1,.96*inside);
     }
     // Neighboring test markers keep their spacing on the flat entrance.
     const p=smooth(5385,5535,f);
     for(let k=-1;k<=1;k++){let [x,y]=project(point(i,(-.77+1.54*p),0,k*.23*(i?1-.72*Math.sin(p*pi):1)));g.fillStyle='#c3efff';g.globalAlpha=inside*smooth(5340,5415,f);g.beginPath();g.arc(x,y,3.6,0,tau);g.fill();}g.globalAlpha=1;
   }
   if(disk>.001){
     if(i===0)for(const a of [0,pi/2])poly([-1,1].map(v=>point(i,1.27*v*Math.cos(a),0,1.27*v*Math.sin(a))),color.ring,2,disk*.83);
     else{
      const circ=A.map(a=>add(c[i],add(mul(R,1.27*Math.cos(a)),mul(U,1.27*Math.sin(a)))));poly(circ,color.ring,3,disk,true);
      for(const a of [0,pi/2])poly(A.map(v=>point(i,1.27*Math.cos(a)*Math.cos(v),1.27*Math.sin(a)*Math.cos(v),1.27*Math.sin(v))),color.ring,1.65,.82*disk);
      for(const z of [-.53,0,.53])poly(A.map(v=>point(i,1.27*Math.sqrt(1-z*z)*Math.cos(v),1.27*Math.sqrt(1-z*z)*Math.sin(v),1.27*z)),color.ring,1.4,.75*disk);
     }
   }
   layer(1);
   if(comparison>.01){
      const [x,y]=project(add(add(c[i],mul(Z,-1.58)),mul(R,1.80)));g.save();g.globalAlpha=comparison*.98;g.strokeStyle=i?color.no:color.yes;g.lineWidth=5;g.lineCap='round';g.lineJoin='round';g.beginPath();
      if(i){g.moveTo(x-10,y-10);g.lineTo(x+10,y+10);g.moveTo(x+10,y-10);g.lineTo(x-10,y+10)}else{g.moveTo(x-14,y);g.lineTo(x-4,y+10);g.lineTo(x+15,y-12)}g.stroke();g.restore();
   }
 }
 return out;
};
})();

