const fs=require('fs'),{c,P}=require('./proper-runtime.cjs')();
const scene=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (3).json','utf8')),initial=scene.camera;
for(const h of [.003,.001,.0003,.0001,.00003]){
 const g=new c.PortalGeometry({...scene.params,a:2.5*h,h,mouths:scene.mouths});P.setup(g);
 const t0=initial.coordinateTime-2,hit=g.intersectMouth4(0,initial.state.q,t0,initial.U,4),en=g._enter4(hit,initial.U,[]);
 let st=en.state,z=[hit.localTime,...st.q],k=P.metric(g,st,z[0]).toCoord(en.k),step=h/10,n=0,errmax=0;
 const tol=Math.max(2e-14,h*h*1e-9),start=z[0];let ok=false;
 for(;n<300000;n++){
  const s=z[3],ds=k[3];if(Math.abs(s)>=g.L-1e-13&&s*ds>0){ok=true;break;}
  const d=Math.abs(ds)>1e-15?(g.L-Math.sign(ds)*s)/Math.abs(ds):Infinity;
  step=Math.min(step,.1,Math.max(1e-14,d*.8));
  const one=P.rk(g,st,z,k,[],step),a=P.rk(g,st,z,k,[],step/2),two=P.rk(g,st,a.z,a.k,[],step/2);
  const error=Math.max(...two.k.map((v,i)=>Math.abs(v-one.k[i])),...two.z.slice(1).map((v,i)=>Math.abs(v-one.z[i+1])/(i===2?h:1)));
  if(error<=tol||step<1e-13){z=two.z;k=two.k;st={...st,q:z.slice(1)};const M=P.metric(g,st,z[0]);errmax=Math.max(errmax,Math.abs(P.md(M.toFrame(k),M.toFrame(k))+1));}
  step*=Math.max(.2,Math.min(2,.85*Math.pow(tol/Math.max(error,1e-30),.2)));
  if(z[0]-start>100)break;
 }
 const frame=P.metric(g,st,z[0]).toFrame(k);console.log(JSON.stringify({h,n,ok,delay:z[0]-initial.coordinateTime,sOverH:z[3]/h,frame,errmax}));
}
