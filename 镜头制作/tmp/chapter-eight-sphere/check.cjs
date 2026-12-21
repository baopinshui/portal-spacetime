require('./transport.js')
const {model,transport,add,dot,cross,mul,unit,R,V0,A,B,C,F,strength}=Octant;
const norm=a=>Math.hypot(...a);
let delta=0,tangent=0,dt=0,under=100,speed=0,dist=99,top=[1e4,0],bottom=[0,0];
const count=658;
for(let k=0;k<count;k++){
 const o=model(k);
 if(k>0&&k!=344){const prev=model(k-1);if(o.q<prev.q)throw Error('backwards');speed=Math.max(speed,o.q-prev.q)}
 if(!o.vis||!o.plane)continue;
 const f=unit(add(o.mid,o.eye,-1)),r=unit(cross(f,o.cameraUp));
 for(const i of [1,-1])for(const j of [1,-1]){
   const p=add(o.P,add(mul(o.v,i),mul(o.w,j)),R*.7*o.plane);
   under=Math.min(under,p[2]);
   const d=add(p,o.eye,-1);const y=(1-o.slide)*540-540/Math.tan(Math.PI/9)*dot(d,o.cameraUp)/dot(d,f);
   if(y<top[0])top=[y,k];if(y>bottom[0])bottom=[y,k];
 }
 const tip=add(o.P,o.v,o.gain*o.L);
 if(o.arrow===1)dist=Math.min(dist,norm(add(tip,o.O,-1))-R);
}
for(const w of [false,true]){
 const vec=q=>{const {v,gain}=transport(q,w);return mul(v,gain)};
 const h=.000001;
 for(let j=0;j<3000;j++){
   const q=(j+.5)/1000,v=vec(q),{p,gain}=transport(q,w);
   const dv=mul(add(vec(q+h),vec(q-h),-1),.5/h);
   const dp=mul(add(transport(q+h,w).p,transport(q-h,w).p,-1),.5/h);
   const a=mul(cross(F,p),w?strength:0);
   const lc=add(dv,p,-dot(dv,p));
   const D=add(add(add(lc,v,-dot(a,dp)),dp,-dot(a,v)),a,dot(dp,v));
   dt=Math.max(dt,norm(D));
   delta=Math.max(delta,Math.abs(norm(v)-gain));
   tangent=Math.max(tangent,Math.abs(dot(p,v)));
 }
 const end=transport(3,w);
 console.log({weyl:w,closure:norm(add(end.p,A,-1)),turn:Math.acos(dot(end.v,V0))*180/Math.PI,scale:end.gain});
}
console.log({tangent,delta,dt,under,dist,top,bottom,speed});
if(delta>1e-12||tangent>1e-12||dt>1e-7||under<0||dist<=0||speed>.04)throw Error('geometry check failed');