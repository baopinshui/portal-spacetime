function centerSpeedStory(k){
  const {layout:prior,view}=referenceStory(663);
  const {add,sub,mul,unit,dot}=PortalStudioCore;
  function ease(a,b){const t=Math.max(0,Math.min(1,(k-a)/(b-a)));return t*t*t*(10+t*(-15+6*t));}
  // Ease the playback clock to a still at first contact. Both the projectile
  // and the gate advance on the same laboratory clock.
  const end=504,start=39,down=100;
  const s=Math.max(0,Math.min(k-start,end-start)),length=end-start;
  const tail=(length-s)/down;
  const filmTime=s<=length-down?s:length-.5*down-down*tail**3*(1-.5*tail);
  const duration=(length-.5*down)/60,t=filmTime/60;
  const angleEnd=.64,angle=angleEnd*t/duration;
  const pivot=prior.gates[0].c;
  const normal=a=>[Math.sin(a),-Math.cos(a),0],tangent=a=>[Math.cos(a),Math.sin(a),0];
  const A={c:pivot,n:normal(angle),u:tangent(angle)},B=prior.gates[1],gates=[A,B];
  function map(p,i){const a=gates[i],b=gates[1-i],q=sub(p,a.c);
    return add(b.c,add([0,0,q[2]],add(mul(b.u,-dot(q,a.u)),mul(b.n,-dot(q,a.n)))));}
  const half=.305,bodyNormal=normal(.30),bodyRight=tangent(.30),direction=unit([.77,.64,.03]);
  const finalN=normal(angleEnd),finalU=tangent(angleEnd);
  const support=half*(Math.abs(dot(finalN,bodyRight))+Math.abs(dot(finalN,bodyNormal)));
  const finalCenter=add(add(pivot,mul(finalU,-.78)),add(mul(finalN,support),[0,0,-1.01]));
  const speed=.70,cube=add(finalCenter,mul(direction,speed*(t-duration)));
  const layout={...prior,view,gates,map,half,cube,bodyNormal,bodyRight,dialCount:0,clockHalf:0,
    pointSize:.054,connect:ease(230,278)};
  const f=unit(sub(view.target,view.eye)),right=unit([f[1],-f[0],0]);
  const up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]];
  function project(p){const d=sub(p,view.eye),scale=540/Math.tan(view.fov*Math.PI/360)/dot(d,f);
    return [960+scale*dot(d,right),540-scale*dot(d,up)];}
  const center=project(cube),ahead=project(add(cube,direction)),ds=ahead.map((v,i)=>v-center[i]);
  const magnitude=Math.hypot(...ds),axis=ds.map(v=>v/magnitude);
  let edge=0;
  for(const i of [-1,1])for(const j of [-1,1])for(const l of [-1,1]){
    const p=project(add(cube,add(mul(bodyRight,i*half),add(mul(bodyNormal,j*half),[0,0,l*half]))));
    edge=Math.max(edge,(p[0]-center[0])*axis[0]+(p[1]-center[1])*axis[1]);
  }
  const tail2=center.map((v,i)=>v+(edge+5)*axis[i]);
  return {layout,view,meta:{cube,center,gateCenter:project(pivot),angle,t,direction,axis,arrowBase:tail2,
    arrowLength:magnitude*.67,arrival:ease(0,36),velocityInk:ease(277,306),connect:layout.connect,
    clearance:dot(sub(cube,pivot),A.n)-half*(Math.abs(dot(A.n,bodyRight))+Math.abs(dot(A.n,bodyNormal)))}};
}
