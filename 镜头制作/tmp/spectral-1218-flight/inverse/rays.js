// Proper time at B, relative to coincidence (s). The first 5 s are a
// static flat cylinder. The prescribed change in the pocket is real.
const L=3.2,V=.2,Q=1/3,K=Math.log(3),T0=16,T1=40,BEGIN=45;
const CEILING=640,RIGHT=8,FOV=106,SPREAD=Math.tan(FOV*Math.PI/360);
const smooth=x=>x<=0?0:x>=1?1:x**4*(35+x*(-84+x*(70-20*x)));
function s(p){return smooth((T1-p)/(T1-T0))}
function size(p){
  const w=(p-5)/35;
  return w<=0?Q:w>=1?1:(2-Math.cos(w*Math.PI))/3;
}
// Profile f in the angular coordinate. A flat collar remains near the mouth.
function profile(u){return smooth((u-.05)/.38)}
const radiusAt=p=>p>0?1.47+2.36*smooth(p/21)+2.54*smooth((p-32.5)/11.5):
  1.47+2.8*smooth(-p/15)+1.42*smooth((-p-16)/39);

// High-c optical reduction of the coframe in 自穿后静态反传送门_局域限制与几何延拓.
// p labels the section at B_0, P is the local time remaining until coincidence.
// On the horizontal section, dP/df=ln(3) s(P) P. The transverse
// coordinate is p*y/P. The remaining optical index is proportional to 1/s(P).
function cellGrid(p,sub=72){
 const knots=[],edge=new Map();
 const staticStart=p>=T1;
 const npos=CEILING;
 function row(j,P,A){
   const r={j,P,z:A,h:staticStart?1:s(P),k:size(P)};
   knots.push(r);edge.set(j,r);
 }
 row(0,p,0);
 function advance(P){
   const a=s(P);
   return [K*a*P,(1-a)*L*p/P+a*V*p];
 }
 function chain(d){
   let P=p,A=0;
   for(let j=0;j<(d<0?RIGHT:npos);j++){
     const a=P,z=A;
     if(staticStart){A+=d*L}
     else if((d>0?a/Q:a)<=T0){
       // If an entire interval is flat, use its exact similarity.
       P=d>0?a/Q:a*Q;A+=d*V*p;
     } else {
       const nsteps=(d<0||j===0)?sub:(j<7?Math.ceil(sub/3):Math.ceil(sub/9));
       let F=0,last=A;
       for(let i=0;i<=nsteps;i++){
         const frac=i/nsteps;
         const u=.05+.38*(d>0?frac:1-frac);
         const f=profile(u)-(d>0?0:1),df=f-F;F=f;
         if(df){
           const [k1,b1]=advance(P),[k2,b2]=advance(P+k1*df*.5);
           const [k3,b3]=advance(P+k2*df*.5),[k4,b4]=advance(P+k3*df);
           P+=df*(k1+2*(k2+k3)+k4)/6;
           A+=df*(b1+2*(b2+b3)+b4)/6;
         }
         const Z=A+L*(u-profile(u))*p/P;
         // Below T0 the coframe's angular coordinate is replaced with
         // the exact flat deck chart. Interpolate only the transition.
         if(P>T0){
           if((Z-last)*d<=0)throw Error('axial coordinate folded '+[p,j,u,P,Z,last]);
           const dfdu=140*(frac*(1-frac))**3/.38;
           const zs=p/P*(L+s(P)*(V*P-K*L*(u-profile(u))-L)*dfdu);
           const xi=(T1-P)/(T1-T0),dsdp=-140*(xi*(1-xi))**3/(T1-T0);
           last=Z;knots.push({P,z:Z,h:s(P),slope:-2*K*P*dsdp*dfdu/zs});
         }
       }
     }
     row((j+1)*d,P,A);
     if(d>0&&j>=3){
       // For all later cells the minimum possible distance in the
       // transverse plane is already outside every aperture and marker.
       if(staticStart&&A>17)break;
       if(P>34&&P*s(P)<p*s(p)/128)break;
       if(P>34&&A*s(P)/s(p)*.70>radiusAt(p)+2.85)break;
     }
   }
 }
 chain(-1);chain(1);
 knots.sort((a,b)=>a.z-b.z);
 const zcam=edge.get(-1).z*.5;
 const i=knots.findIndex(n=>n.z>zcam),a=knots[i-1],b=knots[i];
 let hcam=1,pc=p;
 if(!staticStart&&p>T0){
   // The flat left collar extends backward from the central mouth.
   // A constant f there gives P=p, even at a moving optical midpoint.
   const t=(zcam-a.z)/(b.z-a.z);
   pc=a.P+(b.P-a.P)*t;hcam=s(pc);
 }
 for(const m of knots){
   m.index=hcam/m.h;
   m.n2=m.index*m.index;
   m.ratio=m.P/p;
   m.energy=m.P/pc/m.index;
 }
 const base={z:zcam,n2:1,index:1,slope:a.slope+(b.slope-a.slope)*(zcam-a.z)/(b.z-a.z)};
 return {right:[base,...knots.slice(0,i).reverse()],left:[base,...knots.slice(i)],
     edge,zcam,pc,hcam};
}

// Each row tabulates the transverse distance to an opening. The incoming
// direction cosine is sampled densely, independently of pixel resolution.
// Integrate z(n^2) in the variable sqrt(n^2-b^2), using the first two
// exact moments of the cubic Hermite derivative at the turning point.
function table(p,N=4096,sub=72){
 const {right,left,edge,zcam,pc}=cellGrid(p,sub);
 const count=edge.size;
 const tex=new Float32Array(N*(count+1)), info=new Float32Array(4*count);
 let last=0;
 const B=new Float64Array(N),b2=new Float64Array(N);
 for(let i=0;i<N;i++){
   const m=(i+.5)*.81/N;
   b2[i]=1-m*m;B[i]=Math.sqrt(b2[i]);
 }
 const turn=count*N;
 tex.fill(-1,turn);
 for(const cells of [right,left]){
   const x=new Float64Array(N);
   let imin=0;
   for(let l=1;l<cells.length;l++){
     const n=cells[l],prev=cells[l-1],delta=Math.abs(n.z-prev.z);
     const a=prev.n2,c=n.n2;
     const d1=(c-a)/(prev.slope*a*(n.z-prev.z)),d2=(c-a)/(n.slope*c*(n.z-prev.z));
     const cubic=d1>0&&d2>0&&d1+d2<2.7&&c<a;
     const y2=2*(3-2*d1-d2),y3=3*(d1+d2-2);
     if(c<a){
       while(imin<N&&c<=b2[imin]){
         const i=imin++;
         const t=(a-b2[i])/(a-c);
         const weight=cubic?d1+t*(2*y2/3+8*t*y3/15):1;
         tex[turn+i]=x[i]+2*delta*B[i]*Math.sqrt(a-b2[i])/(a-c)*weight;
       }
     }
     if(a===c){
       for(let i=imin;i<N;i++)x[i]+=delta*B[i]/Math.sqrt(a-b2[i]);
     }else if(cubic){
       for(let i=imin;i<N;i++){
         const w=Math.sqrt(a-b2[i]),z=Math.sqrt(c-b2[i]),l=1/(w+z);
         const r=w*l;
         const m1=(1+r)/3,m2=(3+3*r+2*r*r)/15;
         x[i]+=2*delta*B[i]*l*(d1+y2*m1+y3*m2);
       }
     }else{
       for(let i=imin;i<N;i++)x[i]+=2*delta*B[i]/(Math.sqrt(a-b2[i])+Math.sqrt(c-b2[i]));
     }
     if(n.j!==undefined){
       const j=n.j+RIGHT;
       info.set([n.ratio,n.k,n.index,n.energy],4*j);
       const off=j*N;
       for(let i=0;i<imin;i++)tex[off+i]=-1;
       for(let i=imin;i<N;i++)tex[off+i]=x[i];
       if(n.j>=0){
         last=n.j;
         if(x[N-1]>radiusAt(p)+2.8/n.ratio)break;
       }
     }
   }
 }
 return {tex,info,count,last,pc,zcam,N};
}
if(typeof module!=='undefined')module.exports={table,cellGrid,radiusAt};
