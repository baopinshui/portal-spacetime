const fs=require('fs'),path=require('path'),os=require('os'),vm=require('vm');
const w=__dirname,c=path.join(os.tmpdir(),'portal-ch6-light-approach');
const route=JSON.parse(fs.readFileSync(path.join(c,'route.json'))),cfg=route.cfg;
const html=fs.readFileSync(path.join(w,'../../portal_realtime_v3_3.html'),'utf8');
const mod=vm.createContext({console,Blob,TextEncoder,structuredClone,performance});
for(const s of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(s=>!/x-shader/.test(s[1])).slice(0,-1))vm.runInContext(s[2],mod);
const g=new mod.PortalGeometry({...cfg.params,mouths:cfg.mouths}),P=mod.ProperPortal;
P.setup(g);
const {add,sub,mul,dot,norm,cross}=P,unit=v=>mul(v,1/norm(v));
const ball=cfg.objects.find(o=>o.id==='sphere2');
function trace(frame,px,py){
  const p=route.frames[frame],f=p.f,rt=unit(cross(f,[0,1,0])),up=cross(rt,f),tan=Math.tan(p.fov*Math.PI/360);
  const d=unit(add(f,add(mul(rt,(px-960)/960*tan),mul(up,(540-py)/960*tan))));
  const k=[-1,...d],h=g.intersectMouth4(0,p.eye,p.T,k,12);
  if(!h||!h.face)throw Error('No face at pixel '+[frame,px,py]);
  const touch=add(p.eye,mul(d,h.t)),entry=g._enter4(h,k,[]);
  let state=entry.state,T=entry.time,K=entry.k,exit;
  const pts=[[p.T,...p.eye],[p.T-h.t,...touch]],ex=g._exit4;
  const depthHistory=[];
  if(Math.abs(g.L-g.a)>1e-12)throw Error('The unfolded half-cylinder must span the two faces');
  const unfolded=(q,t)=>g.worldEvent(0,t,g.gluingVector(0,[q[0],q[1],-h.face*q[2]]));
  const seam=unfolded(entry.state.q,entry.time);
  if(norm(sub(seam.q,touch))>1e-6)throw Error('Entry seam mismatch');
  g._exit4=function(st,t,k,vs,side){
    if(side!==-1||st.chart!==entry.state.chart)throw Error('Ray did not return through the same face of A');
    const crossed=ex.call(this,st,t,k,vs,side);
    exit=structuredClone(crossed);
    if(norm(sub(unfolded(st.q,t).q,exit.state.q))>1e-7)throw Error('Return seam mismatch');
    return crossed;
  };
  try{
    for(let j=0;j<500&&!exit;j++){
      const n=g.advance4(state,T,K,.005);
      if(!n.ok)throw Error(n.reason);
      if(!exit){
        if(n.state.chart!==entry.state.chart)throw Error('Rim crossing');
        // Signed meridional arclength s runs from -pi*h/2 to +pi*h/2.
        // Unroll the occupied half-cylinder inward from the struck face.
        const m=unfolded(n.state.q,n.time);
        depthHistory.push(n.state.q[2]+g.L);
        pts.push([m.time,...m.q]);
      }
      T=n.time;state=n.state;K=n.k;
    }
  }finally{g._exit4=ex;}
  if(!exit)throw Error('No exit');
  pts.push([exit.time,...exit.state.q]);
  const travel=unit(exit.k.slice(1)),to=sub(ball.position,exit.state.q);
  const along=dot(to,travel),impact=norm(sub(to,mul(travel,along)));
  if(impact>=ball.size[0]||along<=0)throw Error('Missed blue sphere '+[frame,px,py,impact]);
  const len=along-Math.sqrt(ball.size[0]**2-impact**2);
  const source=add(exit.state.q,mul(travel,len)),emitted=exit.time-len;
  pts.push([emitted,...source]);pts.reverse();
  if(!pts.every((v,i)=>!i||v[0]>=pts[i-1][0]-1e-8))throw Error('Clock ordering');
  return {frame,emitted,inA:exit.time,outA:entry.time,arrival:p.T,pixel:[px,py],impact,face:h.face,maxDepth:Math.max(...depthHistory),pts};
}
const rays=[trace(685,1200,510),trace(850,1330,450)];
fs.writeFileSync(path.join(c,'rays.json'),JSON.stringify(rays));
console.log(rays.map(({frame,emitted,inA,outA,arrival,impact})=>({frame,emitted,inA,outA,arrival,impact})));
