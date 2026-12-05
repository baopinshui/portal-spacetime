window.startBoost = function(landing) {
  cancelAnimationFrame(raf); paused=true; studioExportSize=[1920,1080]; resize();
  const C=PortalStudioCore, {add,sub,mul,dot}=C;
  const scene=structuredClone(landing.scene), start=landing.camera, centers=scene.mouths.map(m=>m.center);
  scene.settings.colorShift=true;
  const target=mul(add(...centers),.5), initial=sub(start.state.q,target);
  const azimuth=Math.atan2(initial[0],initial[2]), horizontal=Math.hypot(initial[0],initial[2]);
  const rad=Math.PI/180, elevation=30*rad, focal=960/Math.tan(landing.fov*rad/2);
  const ground=scene.objects.find(o=>o.id==='ground'), speed=.36, clockRate=4;
  ground.velocity=[-speed,0,0]; ground.time=start.coordinateTime;
  const half=3.38, thickness=.034;
  const boxes=centers.map(c=>add(c,[0,.52,0]));
  for(const [i,center] of boxes.entries()){
    for(let d=0;d<3;d++)for(const sa of [-1,1])for(const sb of [-1,1]){
      const a=(d+1)%3,b=(d+2)%3, pos=center.slice(),size=Array(3).fill(thickness);
      pos[a]+=sa*half;pos[b]+=sb*half;size[d]=half+thickness;
      scene.objects.push({id:'outline-'+[i,d,sa,sb].join('_'),name:'门框线',type:'box',fixed:true,
        chart:0,position:pos,angles:[0,0,0],velocity:[0,0,0],size,time:0,proper:0,
        color:i?[.47,.86,1]:[1,.79,.48],style:0});
    }
  }
  setScene(scene); window.sweepSetup=null;
  Object.assign(settings,{debug:0,rayMix:1,rayMode:1,budget:512,fov:landing.fov,colorShift:true});
  if(bodySegments.filter(o=>o.id.startsWith('outline-')).length!==24)throw Error('Invalid wireframe geometry');
  let wireOn=1;
  window.airBind=program=>{
    gl.uniform1f(gl.getUniformLocation(program,'uCageVisible'),wireOn);
    gl.uniform1f(gl.getUniformLocation(program,'uBaseCellX'),Math.sqrt(1-speed*speed));
  };
  const output=document.createElement('canvas');output.width=1920;output.height=1080;
  const ctx=output.getContext('2d',{alpha:false});
  const smooth=t=>{t=Math.min(1,Math.max(0,t));return t**3*(10-15*t+6*t*t);};
  function pose(k){
    const a=azimuth+landing.orbitStep*(k+1), cs=Math.cos(a),sn=Math.sin(a);
    const eye=add(target,[horizontal*sn,initial[1],horizontal*cs]);
    const r=[cs,0,-sn], up=[-sn*Math.sin(elevation),Math.cos(elevation),-cs*Math.sin(elevation)];
    const forward=[-sn*Math.cos(elevation),-Math.sin(elevation),-cs*Math.cos(elevation)];
    const p={...start,state:{...start.state,q:eye},E:[r,up,forward].map(e=>[0,...e]),
      coordinateTime:start.coordinateTime+clockRate*k/60,properTime:start.properTime+clockRate*k/60};
    const project=point=>{const v=sub(point,eye),scale=focal/dot(v,forward);return [960+scale*dot(v,r),540-scale*dot(v,up)];};
    return {p,project,a};
  }
  function vectorMark(project,c,alpha){
    const base=add(c,[-1.55,half+1.03,-half]), tip=add(base,[3.65,0,0]);
    const [x,y]=project(base),[tx,ty]=project(tip),ang=Math.atan2(ty-y,tx-x);
    const ax=Math.cos(ang),ay=Math.sin(ang),len=Math.hypot(tx-x,ty-y),head=15;
    ctx.save();ctx.globalAlpha=alpha;ctx.translate(x,y);ctx.rotate(ang);
    ctx.beginPath();ctx.moveTo(0,-2.8);ctx.lineTo(len-head,-2.8);ctx.lineTo(len-head,-8.2);
    ctx.lineTo(len,0);ctx.lineTo(len-head,8.2);ctx.lineTo(len-head,2.8);ctx.lineTo(0,2.8);ctx.closePath();
    ctx.lineJoin='round';ctx.strokeStyle='#283039';ctx.lineWidth=3.4;ctx.stroke();ctx.fillStyle='#ff725b';ctx.fill();ctx.restore();
    const mx=(x+tx)/2+ay*13,my=(y+ty)/2-ax*13;
    ctx.save();ctx.globalAlpha=alpha;ctx.font='italic bold 34px Georgia';ctx.textAlign='center';ctx.textBaseline='bottom';
    ctx.lineJoin='round';ctx.strokeStyle='#27313a';ctx.lineWidth=4.8;ctx.strokeText('boost',mx,my);
    ctx.fillStyle='#fffdf8';ctx.fillText('boost',mx,my);ctx.restore();
  }
  const view={rect:[0,0,1920,1080],origin:[0,0],size:[1920,1080]};
  window.boostFrame=k=>{
    const {p,project}=pose(k);C.install(camera,p);window.shiftAmount=smooth(k/12);
    const cage=smooth(k/23),arrow=smooth((k-12)/23);
    ctx.globalAlpha=1;
    if(cage<1){wireOn=0;draw(view,true);ctx.drawImage(canvas,0,0);}
    if(cage>0){wireOn=1;draw(view,true);ctx.globalAlpha=cage;ctx.drawImage(canvas,0,0);}
    ctx.globalAlpha=1;if(arrow>0)boxes.forEach(c=>vectorMark(project,c,arrow));
    return output.toDataURL('image/jpeg',.965).split(',')[1];
  };
  return {frames:291,centers,boxes,half,groundVelocity:ground.velocity,clockRate,speed,colorShift:settings.colorShift,finalPose:pose(290).p,
    samples:[0,1,2,3,4,5,12,17,18,24,100,200,290].map(k=>{const {p,a,project}=pose(k);
      return {k,eye:p.state.q,forward:p.E[2],azimuth:a,groundX:ground.velocity[0]*(p.coordinateTime-ground.time),portals:centers.map(project)};})};
};
