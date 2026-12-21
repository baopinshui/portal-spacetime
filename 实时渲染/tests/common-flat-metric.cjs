const assert=require('assert'),{c,P}=require('./proper-runtime.cjs')();
const I=[[1,0,0],[0,1,0],[0,0,1]],R=[[-1,0,0],[0,1,0],[0,0,-1]],e=Array.from({length:4},(_,i)=>Array.from({length:4},(_,j)=>+(i===j)));
const keys=[{tau:0},{tau:2,a:[.03,-.02,.04],omega:[.06,.07,-.04]},{tau:5,a:[-.04,.025,.015],omega:[-.03,.08,.06]},{tau:8}];
const rotate=v=>v.map((x,i)=>x*(i===1?1:-1)),mouths=[{center:[-20,0,0],basis:I,motion:{keys}},{center:[20,0,0],basis:R,motion:{keys:keys.map(k=>({...k,a:k.a&&rotate(k.a),omega:k.omega&&rotate(k.omega)}))}}];
const g=new c.PortalGeometry({R:2,a:.3,h:.12,mouths});P.setup(g);assert.equal(g.a,.3);assert.equal(g.h,2*.3/Math.PI);
const err=(a,b)=>Math.max(...a.flat().map((v,i)=>Math.abs(v-b.flat()[i]))),metric=(chart,z)=>P.metric(g,{chart,q:z.slice(1)},z[0]);
function connection(chart,z){const M=metric(chart,z),diagonal=e.map(v=>M.gamma(v));return e.map((_,i)=>e.map((_,j)=>P.mul(P.sub(P.sub(M.gamma(P.add(e[i],e[j])),diagonal[i]),diagonal[j]),.5)));}
let curvature=0;
for(const chart of [1,2])for(const time of [1.1,3.3,6.5]){
 const z=[time,.41,-.28,.073],G=connection(chart,z),h=2e-5,der=e.map(v=>{const a=connection(chart,P.add(z,P.mul(v,h))),b=connection(chart,P.sub(z,P.mul(v,h)));return a.map((r,i)=>r.map((x,j)=>P.mul(P.sub(x,b[i][j]),1/(2*h))));});
 for(let a=0;a<4;a++)for(let b=0;b<4;b++)for(let i=0;i<4;i++)for(let j=0;j<4;j++){
  let r=der[i][j][b][a]-der[j][i][b][a];for(let l=0;l<4;l++)r+=G[i][l][a]*G[j][b][l]-G[j][l][a]*G[i][b][l];curvature=Math.max(curvature,Math.abs(r));
 }
}
assert(curvature<2e-7,`common-motion Riemann ${curvature}`);
// Unequal controls exercise every one-form derivative at the seams.
g.mouths=g.mouths.map((m,i)=>i?{...m,motion:{keys:keys.map(k=>({...k,a:k.a&&P.mul(k.a,.37),omega:k.omega&&P.mul(k.omega,-.51)}))}}:m);P.setup(g);
const pull=(G,J)=>J.map(a=>J.map(b=>a.reduce((s,x,i)=>s+x*P.dot(G[i],b),0)));
function collar(sigma,x,phi,sg){
 const b0=g.a-g.h*Math.cos(sigma/g.h),p0=Math.sin(sigma/g.h),pp0=Math.cos(sigma/g.h)/g.h,A=p0/(2*b0),dA=(pp0*b0-p0*p0)/(2*b0*b0),cp=Math.cos(phi),sp=Math.sin(phi);
 if(x<=0){const r=g.R+x,J=[[1,0,0,0],[0,0,0,1],[0,cp,sp,0],[0,-r*sp,r*cp,0]];return pull(metric(sg>0?1:2,[3.3,r*cp,r*sp,sigma]).g,J);}
 const s=sigma+A*x*x,b=g.a-g.h*Math.cos(s/g.h),p=Math.sin(s/g.h),ss=1+dA*x*x,sx=2*A*x,theta=sg*(Math.PI/2-x/b),J=[[1,0,0,0],[0,ss,sg*x*p*ss/(b*b),0],[0,sx,sg*(-1/b+x*p*sx/(b*b)),0],[0,0,0,1]];
 return pull(metric(3,[3.3,s,theta,phi]).g,J);
}
function diff(a,b,scale){return a.map((r,i)=>r.map((v,j)=>(v-b[i][j])*scale));}
function slope(f,x,direction,h){const a=f(x),b=f(x+direction*h),d=f(x+direction*2*h);return a.map((r,i)=>r.map((v,j)=>direction*(-3*v+4*b[i][j]-d[i][j])/(2*h)));}
let seam=0;
for(const sg of [-1,1])for(const s of [-.19,0,.17]){const f=x=>collar(s,x,.61,sg);seam=Math.max(seam,err(slope(f,0,1,1e-5),slope(f,0,-1,1e-5)));}
assert(seam<3e-6,`face/rim first jet ${seam}`);
function exterior(chart,z,side){const cap=side?1:-1,s=chart===3?z[1]:z[3],D=P.data(g,0,z[0])[side],b=cap*s,sg=chart===2?-1:1;let y,J;
 if(chart===3){const cb=Math.cos(z[2]),sb=Math.sin(z[2]),cp=Math.cos(z[3]),sp=Math.sin(z[3]),r=g.R+b*cb;y=[r*cp,r*sp,b*sb];J=[[cap*cb*cp,cap*cb*sp,cap*sb],[-b*sb*cp,-b*sb*sp,b*cb],[-r*sp,r*cp,0]];}
 else{y=[z[1],z[2],sg*cap*s];J=[[1,0,0],[0,1,0],[0,0,sg*cap]];}
 const W=P.cross(D.w,y),N=1+P.dot(D.a,y),G=Array.from({length:4},()=>Array(4).fill(0));G[0][0]=-N*N+P.dot(W,W);
 for(let i=0;i<3;i++){G[0][i+1]=G[i+1][0]=P.dot(W,J[i]);for(let j=0;j<3;j++)G[i+1][j+1]=P.dot(J[i],J[j]);}return G;
}
let mouthJet=0;
for(const chart of [1,2,3])for(const side of [0,1]){
 const cap=side?1:-1,z=chart===3?[3.3,cap*g.a,.43,.7]:[3.3,.3,-.2,cap*g.a],si=chart===3?1:3;
 assert(err(metric(chart,z).g,exterior(chart,z,side))<1e-12);
 const f=s=>{const q=z.slice();q[si]=s;return s*cap<=g.a?metric(chart,q).g:exterior(chart,q,side);};mouthJet=Math.max(mouthJet,err(slope(f,z[si],cap,1e-5),slope(f,z[si],-cap,1e-5)));
}
assert(mouthJet<3e-6,`mouth first jet ${mouthJet}`);
// Purely inertial scenes retain all original shape parameters and methods.
for(const h of [.03,.12,.3,.45]){const old=new c.PortalGeometry({R:2,a:.3,h,mouths:mouths.map(m=>({...m,motion:undefined}))});P.setup(old);assert.equal(old.h,h);assert.equal(old.L,Math.PI*h/2);for(const [name,fn] of Object.entries(P.original))assert.strictEqual(old[name],fn);}
console.log('PASS arbitrary common-motion flatness, both faces, C1 rim/exterior seams, inertial shape freedom',{curvature,seam,mouthJet});
