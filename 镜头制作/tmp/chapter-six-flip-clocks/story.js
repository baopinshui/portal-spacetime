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

function renderFilm(k){
  const {layout,view}=flipStory(k);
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
