function flipStory(k){
  const {add,sub,mul,unit,dot}=PortalStudioCore;
  const limit=x=>Math.max(0,Math.min(1,x)),smooth=x=>x*x*x*(10+x*(-15+6*x));
  const ease=(a,b)=>smooth(limit((k-a)/(b-a)));
  const mix=(a,b,s)=>add(a,mul(sub(b,a),s));
  // Integral of a cubic smoothstep velocity ramp over its unit interval.
  const rampIntegral=x=>x*x*x*(1-.5*x);
  const speedTime=k<16?16*rampIntegral(k/16):k-8;
  const spinStart=555,spinEnd=875,ramp=21,duration=spinEnd-spinStart;
  const s=Math.max(0,Math.min(duration,k-spinStart));
  const elapsed=s<ramp?ramp*rampIntegral(s/ramp):
    s>duration-ramp?duration-ramp-ramp*rampIntegral((duration-s)/ramp):s-.5*ramp;
  const T=16,omega=2*Math.PI/T,rimSpeed=.8,c=1,R=rimSpeed/omega;
  const time=T*elapsed/(duration-ramp),angle=omega*time;
  const radii=[0,.5*R,R];
  const times=radii.map(r=>time*Math.sqrt(1-(omega*r/c)**2));
  const single=k>=337,build=ease(341,485),close=1-ease(269,330);
  const cube=[-2.03,.30,.72],initialNormal=unit([.74,-.67,0]);
  function mouth(c,n){return {c,n,u:[-n[1],n[0],0]};}
  const oldOffset=-169*.018+316*.0065+.0065*speedTime;
  const radius=single?R*build:1.21*close;
  const n=single?[Math.sin(angle),-Math.cos(angle),0]:initialNormal;
  const A=mouth(single?[0,.32,radius+.105]:add([cube[0],cube[1],1.275],mul(n,oldOffset)),n);
  const B=single?mouth([6.6,.98,R+.105],unit([-.43,-.90,0])):mouth([2.16,1.12,1.275],unit([.73,-.68,0]));
  const gates=[A,B];
  function map(p,i){const a=gates[i],b=gates[1-i],q=sub(p,a.c);
    return add(b.c,add([0,0,q[2]],add(mul(b.u,-dot(q,a.u)),mul(b.n,-dot(q,a.n)))));}
  const turn=ease(204,487),inspect=ease(889,1049);
  const eye=mix(mix([-5.35,-10.1,3.55],[.12,-11.75,4.30],turn),[.51,-9.30,3.52],inspect);
  const target=mix(mix([.15,2.65,2.13],[.13,.32,2.01],turn),[.69,.32,2.02],inspect);
  const view={eye,target,fov:38-9*turn-1.8*inspect};
  const axisAlpha=1-ease(131,170);
  const layout={view,gates,cube,half:single?0:.5*(1-ease(267,317)),radius,
    open:single?build:close,group:[0,0,1],map,single,axisAlpha,
    axis:axisAlpha>0?{radius:Infinity,direction:A.u,draw:1,arrow:1}:null,
    clockHalf:.405*ease(499,548),times,radii};
  const f=unit(sub(target,eye)),right=unit([f[1],-f[0],0]);
  const up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]];
  const project=p=>{const q=sub(p,eye),d=540/Math.tan(view.fov*Math.PI/360)/dot(q,f);
    return [960+d*dot(q,right),540-d*dot(q,up)];};
  return {layout,view,meta:{time,angle,times,axisAlpha,eye,radius,clockHalf:layout.clockHalf,
    gateTop:project(add(A.c,[0,0,radius])),blockBase:project(add(cube,[0,0,-.5])),
    clocks:radii.map(r=>project(add(A.c,mul(A.u,r))))}};
}

function referenceStory(k,centerOnly=false){
  const {layout:prior,view:incoming}=flipStory(1333);
  const {add,sub,mul,dot,unit}=PortalStudioCore;
  const clamp=x=>Math.max(0,Math.min(1,x));
  const ease=(a,b)=>{const t=clamp((k-a)/(b-a));return t*t*t*(10+t*(-15+6*t));};
  // Ease into and out of the orbit while preserving a steady sweep between them.
  const ramp=60,span=610,s=Math.max(0,Math.min(k,span));
  const integral=x=>x*x*x*(1-.5*x);
  const distance=s<ramp?ramp*integral(s/ramp):s>span-ramp?
    span-ramp-ramp*integral((span-s)/ramp):s-.5*ramp;
  const pivot=prior.gates[0].c,offset=sub(incoming.eye,pivot);
  const horizontal=Math.hypot(offset[0],offset[1]),rad=Math.PI/180;
  const azimuth=Math.atan2(offset[0],-offset[1])+29*rad*distance/(span-ramp);
  const elevation=Math.atan2(offset[2],horizontal)+10.8*rad*ease(0,227);
  const length=Math.hypot(...offset)*(1+.105*ease(0,226));
  const eye=add(pivot,mul([Math.cos(elevation)*Math.sin(azimuth),-Math.cos(elevation)*Math.cos(azimuth),Math.sin(elevation)],length));
  const target=add(incoming.target,[-.13*ease(0,225)-.50*ease(453,611),0,.055*ease(0,225)]);
  const view={eye,target,fov:incoming.fov};
  const pulse=(a,b)=>ease(a,a+15)*(1-ease(b-17,b));
  const highlight=[pulse(229,300),pulse(299,374),pulse(373,448)];
  const remove=ease(550,604);
  const layout={...prior,view,highlight,dialCount:(centerOnly||remove===1)?1:3};
  const f=unit(sub(target,eye)),right=unit([f[1],-f[0],0]);
  const up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]];
  function project(p){
    const q=sub(p,eye),d=540/Math.tan(view.fov*Math.PI/360)/dot(q,f);
    return [960+d*dot(q,right),540-d*dot(q,up)];
  }
  return {view,layout,meta:{eye,target,highlight,remove,labelAlpha:1-ease(12,75),
    times:layout.times,clocks:layout.radii.map(r=>project(add(pivot,mul(layout.gates[0].u,r))))}};
}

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

function renderFilm(k){
  const {layout,view}=centerSpeedStory(k);
  const {dot,mul,sub,add,unit}=PortalStudioCore;
  const story={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
  window.table=layout;window.tableFrame=k;window.showPaper=false;
  if(layout.open>.002){
    const f=unit(sub(view.target,view.eye)),r=unit([f[1],-f[0],0]);
    const up=[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]],focal=540/Math.tan(view.fov*Math.PI/360);
    window.portalROI=layout.gates.map(g=>{
      const screen=[];
      for(const u of [-1,1])for(const z of [-1,1]){
        const delta=sub(add(g.c,add(mul(g.u,u*(layout.radius+.09)),[0,0,z*(layout.radius+.09)])),view.eye);
        const fac=focal/dot(delta,f);
        screen.push([960+fac*dot(delta,r),540+fac*dot(delta,up)]);
      }
      const low=[0,1].map(j=>Math.min(j?1080:1920,Math.max(0,Math.floor(Math.min(...screen.map(p=>p[j])))-3)));
      const high=[0,1].map(j=>Math.min(j?1080:1920,Math.max(0,Math.ceil(Math.max(...screen.map(p=>p[j])))+3)));
      return [...low,Math.max(0,high[0]-low[0]),Math.max(0,high[1]-low[1])];
    });
    for(let i=0;i<(layout.single?1:2);i++){
      const a=layout.gates[i],b=layout.gates[1-i];
      // On the single flipping mouth the eye changes sides twice in one turn.
      const face=layout.single && dot(sub(view.eye,a.c),a.n)<0?-1:1;
      const clip=mul(b.n,face);
      window.introCam={eye:layout.map(view.eye,i),target:layout.map(view.target,i),fov:view.fov};
      window.exitCut=[...clip,-dot(clip,b.c)];window.portalPass=i+1;
      PortalPaperRender.frame(1920,1080,story);
    }
  }
  window.exitCut=null;window.portalPass=0;window.introCam=view;
  return PortalPaperRender.frame(1920,1080,story).toDataURL('image/jpeg',.982).split(',')[1];
}
