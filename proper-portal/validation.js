(function(root){'use strict';const P=root.ProperPortal,{add,sub,mul,dot,norm}=P;
// A conservative world-tube certificate, not sparse collision samples. Every
// material point is subluminal, so center separation is 2-Lipschitz in lab time.
function radius(tr,r){return tr.active?r/(1-tr.accelSupport):r;}
// Bound the actual Hermite center velocity using its quadratic Bezier
// derivative control points. This remains conservative at SI speeds.
function speedBound(tr){if(!tr.active)return norm(tr.m.velocity||[0,0,0]);if(tr._speedBound!==undefined)return tr._speedBound;let bound=0;for(let i=0;i<tr.samples.length-1;i++){const a=tr.samples[i],b=tr.samples[i+1],v=[a.F[0],sub(mul(sub(b.z,a.z),3/(b.t-a.t)),add(a.F[0],b.F[0])),b.F[0]],dt=Math.min(...v.map(x=>x[0]));if(!(dt>0))return 2;bound=Math.max(bound,...v.map(x=>norm(x.slice(1))/dt));}return tr._speedBound=bound*(1+1e-10)+1e-20;}
function tail(tr,T){const s=tr.centerAt(T),v=s.F[0].slice(1).map(x=>x/s.F[0][0]);return {p:s.z.slice(1),v};}
function tailGap(a,b,T,sign,r){const A=tail(a,T),B=tail(b,T),p=sub(A.p,B.p),v=mul(sub(A.v,B.v),sign),vv=dot(v,v),t=vv?Math.max(0,-dot(p,v)/vv):0;return norm(add(p,mul(v,t)))-r;}
// Infinite periodic histories live inside an affine, drifting spatial tube.
// Certify its distance from every finite interval / inertial tail analytically.
function envelopes(tr,r){if(!tr.active)return [{p:tr.m.center,v:tr.m.velocity||[0,0,0],r,lo:-Infinity,hi:Infinity}];const box=P.bounds(tr,radius(tr,r)),p=box.lo.slice(1).map((x,i)=>(x+box.hi[i+1])/2),extent=box.lo.slice(1).map((x,i)=>(box.hi[i+1]-x)/2),middle={p,v:tr.loop?tr.drift:[0,0,0],r:0,extent,lo:box.lo[0],hi:box.hi[0]};if(tr.loop)return [{...middle,lo:-Infinity,hi:Infinity}];return [middle,...[-1,1].map(sign=>{const T=sign<0?box.lo[0]:box.hi[0],s=tail(tr,T);return {p:sub(s.p,mul(s.v,T)),v:s.v,r,lo:sign<0?-Infinity:T,hi:sign<0?T:Infinity};})];}
function envelopeGap(A,B){const lo=Math.max(A.lo,B.lo),hi=Math.min(A.hi,B.hi);if(lo>hi)return Infinity;const p=sub(A.p,B.p),v=sub(A.v,B.v),e=add(A.extent||[0,0,0],B.extent||[0,0,0]),cuts=[lo,hi];for(let j=0;j<3;j++)if(v[j])for(const sign of [-1,1]){const t=(sign*e[j]-p[j])/v[j];if(t>lo&&t<hi)cuts.push(t);}cuts.sort((a,b)=>a-b);let best=Infinity;const value=t=>Math.hypot(...p.map((x,j)=>Math.max(0,Math.abs(x+t*v[j])-e[j])));for(let k=0;k<cuts.length-1;k++){const a=cuts[k],b=cuts[k+1],mid=Number.isFinite(a+b)?(a+b)/2:Number.isFinite(a)?a+1:Number.isFinite(b)?b-1:0;let vv=0,pv=0;for(let j=0;j<3;j++){const z=p[j]+mid*v[j];if(Math.abs(z)>e[j]){vv+=v[j]*v[j];pv+=(p[j]-Math.sign(z)*e[j])*v[j];}}best=Math.min(best,value(Math.max(a,Math.min(b,vv?-pv/vv:mid))));}return best-A.r-B.r;}

function validate(g){const data=P.setup(g);if(!data.active)return root.PortalCollision.validate(g.mouths,g.R,g.a);const r=g.R+g.a;let clearance=Infinity;
 for(let i=0;i<data.tracks.length;i++)for(let j=i+1;j<data.tracks.length;j++){const A=data.tracks[i],B=data.tracks[j];if(!A.active&&!B.active){clearance=Math.min(clearance,root.PortalCollision.validate([g.mouths[i],g.mouths[j]],g.R,g.a).clearance);continue;}if(A.loop||B.loop){const gap=Math.min(...envelopes(A,r).flatMap(a=>envelopes(B,r).map(b=>envelopeGap(a,b))));if(gap<=1e-7)throw Error('门 '+i+' 与 '+j+' 的无限循环包络可能相交；请增大间隔或减小运动幅度');clearance=Math.min(clearance,gap);continue;}const boxes=[A,B].filter(t=>t.active).map(t=>P.bounds(t,r)),lo=Math.min(...boxes.map(b=>b.lo[0])),hi=Math.max(...boxes.map(b=>b.hi[0])),rr=radius(A,r)+radius(B,r);let gap=Math.min(tailGap(A,B,lo,-1,2*r),tailGap(A,B,hi,1,2*r));if(gap<=1e-7)throw Error('运动轨迹两端的惯性延续可能使门 '+i+' 与 '+j+' 相交；请调整横向位置或最终速度');clearance=Math.min(clearance,gap);
  let t=lo,count=0;while(t<hi&&count++<20000){gap=norm(sub(A.centerAt(t).z.slice(1),B.centerAt(t).z.slice(1)))-rr;if(gap<=1e-7)throw Error('门 '+i+' 与 '+j+' 的运动包络过近，无法保证有限门体互不相交；请增大间隔');clearance=Math.min(clearance,gap);t+=Math.min(hi-t,Math.max(1e-8,.48*gap/Math.max(1e-20,speedBound(A)+speedBound(B))));}if(t<hi)throw Error('动态门分离验证超出预算；请缩短轨迹或增加门间距');
 }return {ok:true,clearance,allTimes:true,method:'proper-worldtube-lipschitz-certificate'};
}
P.validate=validate;P.envelopes=envelopes;P.speedBound=speedBound;
})(globalThis);

