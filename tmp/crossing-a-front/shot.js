window.makeSplit = function () {
  cancelAnimationFrame(raf);
  paused = true;
  studioExportSize = [1920,1080];
  resize();
  const C = PortalStudioCore, g = geometry, {eye,target,verticalFov} = matchCamera(594);
  const fullFov = 360/Math.PI*Math.atan((16/9)*Math.tan(verticalFov*Math.PI/360));
  const forward = C.unit(C.sub(target,eye));
  camera.reset({chart:0,pair:0,q:eye},forward,[0,1,0]);
  camera.coordinateTime = camera.properTime = 33.72 + (595-358)/60;
  settings.fov = fullFov;
  const saved=getState();
  const scene = {params:saved.params,mouths:saved.mouths,objects:saved.objects,camera:C.snapshot(camera),settings:{...saved.settings,timeScale:1}};
  const angles = (p,t) => {const d=C.sub(p,t);return [Math.atan2(d[0],d[2])*180/Math.PI,-Math.atan2(d[1],Math.hypot(d[0],d[2]))*180/Math.PI,0]};
  const poseAngles = s => {const b=s.E.map(e=>e.slice(1));b[2]=C.mul(b[2],-1);return [Math.atan2(b[2][0],b[2][2]),Math.asin(C.clamp(-b[2][1],-1,1)),Math.atan2(b[0][1],b[1][1])].map(a=>a*180/Math.PI)};
  const smooth=u=>u*u*u*(10+u*(-15+6*u));
  const side=[1,-1], z=3.9, mouth=(m,d)=>g.worldPoint(m,[.32,.48,d],0);
  const entry=m=>mouth(m,side[m]*z), axis=m=>angles(entry(m),mouth(m,0));
  const over=poseAngles(scene.camera);
  const orientation=(a,b,u)=>{const B=C.basis(C.slerp(C.quat(a),C.quat(b),u));return poseAngles({E:[B[0],B[1],C.mul(B[2],-1)].map(v=>[0,...v])})};
  const shots=[],events=[];
  let states=[scene.camera,scene.camera],frame=0;
  function add(id,n,maker,layoutKeys){
    const duration=n/60;
    const cameras=states.map((s,i)=>({id:i?'B':'A',mode:'static',fov:88,...maker(s,i,duration)}));
    states=cameras.map((spec,i)=>{
      const tr=C.cameraTrack(states[i],spec,g,duration);
      let old=tr.sample(0).state.chart;
      for(let j=1;j<=2*n;j++){
        const current=tr.sample(j/120).state.chart;
        if(current!==old){events.push([spec.id,frame+j/2,old,current]);old=current;}
      }
      return tr.end();
    });
    shots.push({id,kind:'physics',duration,cameras,layout:{axis:'horizontal',dividerColor:'#ffffff',dividerWidth:3,keys:layoutKeys||[{t:0,framing:1,dividerOpacity:1}]},diagram:{visible:false}});frame+=n;
  }
  const key=(n,framing,dividerOpacity)=>({t:n/60,framing,dividerOpacity});
  function flight(s,i,d,ret){
    const start=s.state.q, end=ret?eye:entry(i);
    const aerial=ret?(i?[15,13,3]:[-18,7,1]):(i?[-5,12,-2]:[-13.3,7,8.8]);
    const outside=mouth(i,side[i]*(z+2.7));outside[1]+=1.3; if(ret){outside.splice(0,3,...C.add(start,C.add(C.mul(C.sub(start,g.mouths[i].center),.55),[0,3.6,0])));}
    const trajectory=[{t:0,position:start,out:ret?outside:aerial,ease:'linear'},{t:1,position:end,in:ret?aerial:outside}];
    const from=poseAngles(s),finish=ret?over:axis(i),path=[];
    for(let j=0;j<=90;j++){
      const u=j/90,v=smooth(u),p=C.path(trajectory,v).position;
      const aim=angles(p,mouth(i,0));
      let angle=ret?orientation(aim,finish,smooth(u)):orientation(from,aim,smooth(Math.min(1,u/.73)));
      if(ret){const tracked=C.mix(mouth(i,0),target,smooth(u));angle=orientation(from,angles(p,tracked),smooth(Math.min(1,u/.28)));}
      else angle=orientation(angle,finish,smooth(Math.max(0,(u-.69)/.31)));
      path.push({t:d*u,position:p,angles:angle,ease:'linear'});
    }
    return {chart:0,path,fovKeys:[{t:0,value:ret?88:fullFov},{t:d,value:ret?fullFov:88}]};
  }
  add('从实际斜俯机位分别推向两门',243,(s,i,d)=>flight(s,i,d,false),[key(0,0,0),key(12,0,0),key(57,.15,1),key(188,1,1)]);
  function crossing(id,n){
    add(id,n,(s,i,d)=>{
      const ramp=.30, distance=2*(z-scene.params.a)+Math.PI*scene.params.h, speed=distance/(d-ramp);
      return {controls:[{t:0,velocity:[0,0,0]},{t:ramp,velocity:[0,0,speed]},{t:d-ramp,velocity:[0,0,speed]},{t:d,velocity:[0,0,0]}],viewRotation:[{t:0,angles:[0,0,0]},{t:d*.42,angles:[0,0,0]},{t:d*.98,angles:[i?-180:180,0,0]}]};
    });
  }
  crossing('从各自一侧穿门并回望',134);
  add('在出口分别绕到另一侧',115,(s,i,d)=>{
    const m=1-i,center=g.mouths[m].center,delta=C.sub(s.state.q,center),goal=C.sub(entry(m),center);
    const from=Math.atan2(delta[0],delta[2]),to=Math.atan2(goal[0],goal[2]);
    let turn=Math.atan2(Math.sin(to-from),Math.cos(to-from));
    const path=[],initial=poseAngles(s);
    for(let j=0;j<=90;j++){
      const u=j/90,v=smooth(u),theta=from+turn*v,r=C.mix(Math.hypot(delta[0],delta[2]),Math.hypot(goal[0],goal[2]),v);
      const p=C.add(center,[r*Math.sin(theta),C.mix(delta[1],goal[1],v)+.94*Math.sin(Math.PI*v)**2,r*Math.cos(theta)]);
      const look=angles(p,mouth(m,0));
      const a=orientation(orientation(initial,look,smooth(Math.min(1,u/.4))),axis(m),smooth(Math.max(0,(u-.75)/.25)));
      path.push({t:d*u,position:p,angles:a,ease:'linear'});
    }
    return {chart:0,path};
  });
  crossing('反向第二次穿门并回望',134);
  const homeEye=g.worldPoint(0,[0,.05*scene.params.R,g.B+3*scene.params.R],0);
  const homeTarget=g.worldPoint(0,[0,.05*scene.params.R,0],0);
  const homeAngles=angles(homeEye,homeTarget);
  function mergeAtA(s,i,d) {
    const start=s.state.q, initial=poseAngles(s),path=[];
    const center=g.mouths[0].center,offset=C.sub(start,center);
    const startAz=Math.atan2(offset[0],offset[2]);
    const radius=Math.hypot(offset[0],offset[2]);
    const fromB=[{t:0,position:start,out:C.add(start,[4.4,4.0,2]),ease:'linear'},
                 {t:1,position:homeEye,in:C.add(homeEye,[9,3.8,4.8])}];
    for(let j=0;j<=100;j++){
      const u=j/100,v=smooth(u);
      const r=C.mix(radius,g.B+3*scene.params.R,v),az=startAz*(1-v);
      const p=i?C.path(fromB,v).position:C.add(center,[r*Math.sin(az),C.mix(offset[1],.05*scene.params.R,v)+.85*Math.sin(Math.PI*v)**2,r*Math.cos(az)]);
      const trackTarget=i?C.mix(mouth(1,0),homeTarget,v):homeTarget;
      const gaze=orientation(initial,angles(p,trackTarget),smooth(Math.min(1,u/.28)));
      path.push({t:u*d,position:p,angles:gaze,ease:'linear'});
    }
    return {chart:0,path,fovKeys:[{t:0,value:88},{t:d,value:110}]};
  }
  add('从两侧汇入 A 门正面的初始视角',216,mergeAtA,[key(0,1,1),key(59,1,1),key(203,0,1),key(216,0,0)]);
  add('正面看向 A 门',44,()=>({fov:110,path:[{t:0,position:homeEye,angles:homeAngles}]}),[key(0,0,0)]);
  if(frame!==886||events.length!==8)throw Error(JSON.stringify({frame,events}));
  const doc={version:'portal-studio-1',scene,timeline:{fps:60,width:1920,height:1080,shots}};
  portalStudio.load(doc);portalStudio.exporting=true;portalStudio.clean(true);resizePending=true;
  return {events,doc};
};
