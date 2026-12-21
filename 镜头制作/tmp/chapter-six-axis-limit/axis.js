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
