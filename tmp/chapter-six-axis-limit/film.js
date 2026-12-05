// Construction geometry at one instant of the moving gate. Each candidate
// axis is at rest in the tabletop frame; the family has the same rim speed.
function axisStory(frame) {
  const {add,sub,mul,unit,dot}=PortalStudioCore;
  function ease(a,b){
    const t=Math.max(0,Math.min(1,(frame-a)/(b-a)));
    return t*t*t*(10+t*(-15+6*t));
  }
  const cube=[-2.03,.30,.72], n=unit([.74,-.67,0]), u=[-n[1],n[0],0];
  const gate=add([cube[0],cube[1],1.275],mul(n,-169*.018+316*.0065));
  const speed=60*.0065;
  const stops=[[2.6,158,229],[3.9,248,306],[7.8,327,400],[39,421,484]];
  let curvature=1/stops[0][0];
  for(let j=0;j<stops.length;j++){
    const [radius,a,b]=stops[j], next=stops[j+1];
    if(frame>=a){
      const weight=ease(a,b);
      curvature=(1-weight)/radius+(next?weight/next[0]:0);
    }
  }
  const radius=curvature>0?1/curvature:Infinity;
  const follow=(1-2.6*curvature);
  const blend=(a,b)=>add(a,mul(sub(b,a),follow));
  const view={eye:blend([.45,-10.8,6.7],[-5.35,-10.1,3.55]),
              target:blend([0,.3,1.02],[.15,2.65,2.13]),fov:34+4.0*follow};
  const axis={radius,direction:u,draw:ease(6,62),arrow:ease(29,80)};
  const f=unit(sub(view.target,view.eye)),right=unit([f[1],-f[0],0]);
  const up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]];
  function screen(p){
    const d=sub(p,view.eye),k=540/Math.tan(view.fov*Math.PI/360)/dot(d,f);
    return [960+k*dot(d,right),540-k*dot(d,up)];
  }
  return {axis,cube,gate,n,view,speed,omega:speed*curvature,
          gateTop:screen(add(gate,[0,0,1.21])),blockBase:screen(add(cube,[0,0,-.5])),
          blockCenter:screen(cube)};
}

function renderFilm(frame){
  const geom=PortalStudioCore,{unit,add,sub,mul,dot}=geom;
  const state=axisStory(frame),view=state.view;
  const cube=[-2.03,.30,.72],half=.50,R=1.21,z=1.275;
  const offset=-169*.018+316*.0065;
  function mouth(c,n){return {c,n,u:[-n[1],n[0],0]};}
  const n=unit([.74,-.67,0]);
  const A=mouth(add([cube[0],cube[1],z],mul(n,offset)),n);
  const B=mouth([2.16,1.12,z],unit([.73,-.68,0]));
  const gates=[A,B];
  function map(p,i){
    const a=gates[i],b=gates[1-i],q=sub(p,a.c);
    return add(b.c,add([0,0,q[2]],add(mul(b.u,-dot(q,a.u)),mul(b.n,-dot(q,a.n)))));
  }
  const layout={axis:state.axis,view,gates,cube,half,radius:R,open:1,group:[0,0,1],map};
  const story={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
  window.table=layout;window.tableFrame=frame;window.showPaper=false;
      if(layout.open>.002){
      const f=geom.unit(geom.sub(view.target,view.eye)),r=geom.unit([f[1],-f[0],0]);
      const up=[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]],focal=540/Math.tan(view.fov*Math.PI/360);
      window.portalROI=layout.gates.map(g=>{
        const screen=[];
        for(const i of [-1,1])for(const l of [-1,1]){
          const p=geom.add(g.c,geom.add(geom.mul(g.u,i*(layout.radius+.08)),[0,0,l*(layout.radius+.08)]));
          const delta=geom.sub(p,view.eye),fac=focal/geom.dot(delta,f);
          screen.push([960+fac*geom.dot(delta,r),540+fac*geom.dot(delta,up)]);
        }
        const low=[0,1].map(j=>Math.max(0,Math.floor(Math.min(...screen.map(p=>p[j])))-3));
        const high=[0,1].map(j=>Math.min(j?1080:1920,Math.ceil(Math.max(...screen.map(p=>p[j])))+3));
        return [...low,high[0]-low[0],high[1]-low[1]];
      });
      for(let i=0;i<2;i++){
        const dest=layout.gates[1-i],n=dest.n;
        window.introCam={eye:layout.map(view.eye,i),target:layout.map(view.target,i),fov:view.fov};
        window.exitCut=[...n,-geom.dot(n,dest.c)];window.portalPass=i+1;
        PortalPaperRender.frame(1920,1080,story);
      }
    }
    window.exitCut=null;window.portalPass=0;window.introCam=view;

  return PortalPaperRender.frame(1920,1080,story).toDataURL('image/jpeg',.982).split(',')[1];
}
