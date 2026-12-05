window.beginSix=async function(width){
  cancelAnimationFrame(raf);paused=true;
  const copy=x=>JSON.parse(JSON.stringify(x));
  const {add,sub,mul,dot,cross}=ProperPortal;
  const unit=v=>mul(v,1/Math.hypot(...v)),mix=(a,b,u)=>add(a,mul(sub(b,a),u));
  const up=[0,1,0],axis=a=>[Math.cos(a),0,-Math.sin(a)],normal=a=>[Math.sin(a),0,Math.cos(a)];
  const original=getState();
  const ground=original.objects.find(o=>o.id==='ground');
  if(original.mouths.length!==4||!ground||!original.objects.some(o=>o.id==='loopClock'))throw Error('Unexpected v3.3 default scene');
  /*previous shot*/
  const renderSettings={...original.settings,rayMode:0,rayMix:0,lightSpeed:1,transferEnabled:false,dynamicScale:1,
    doppler:true,colorShift:true,brightnessMin:.25,brightnessMax:4,budget:768,step:.08,fogDistance:0,debug:0,exposure:1.5,fov:73};
  const oldScene={params:shape,mouths:[oldA,B],objects:[ground],settings:renderSettings};
  const mouths=copy(original.mouths.slice(0,2)),objects=original.objects.filter(o=>o.id!=='loopClock');
  const spin=.16*Math.min(1,2.3/(original.params.R+original.params.a));
  mouths[0].motion={mode:'loop',reference:0,keys:[0,2*Math.PI/spin].map(tau=>({tau,a:[0,0,0],omega:[0,spin,0]}))};
  const newScene={params:original.params,mouths,objects,settings:renderSettings};
  const W=1920,H=1080,scale=width/W,height=width*9/16;
  studioExportSize=[width,height];resize();
  const view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ink=film.getContext('2d',{alpha:false});
  let active='';
  async function scene(id){
    if(id===active)return;
    setScene(id==='old'?oldScene:newScene);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();active=id;
    if(stopped||gl.isContextLost())throw Error('Renderer stopped in '+id);
  }
  // Integrate the playback rate. The one-second plateau retains a trace of motion.
  const slow=.009,slowAt=156,slowEnd=slowAt+60,ramp=8;
  function area(k,a,b){const u=Math.min(1,Math.max(0,(k-a)/(b-a)));return (b-a)*(u**6-3*u**5+2.5*u**4)+Math.max(0,k-b);}
  const tau=k=>k-(1-slow)*(area(k,slowAt-ramp,slowAt)-area(k,slowEnd,slowEnd+ramp));
  const assembly=tau(slowAt),descentAt=177;
  const orbitAxis=[ground.position[0],0,ground.position[2]],overheadDistance=113;
  const outset=[.15,-.12,-.25],startAz=.26+.015*(2856-560)/60;
  const finishEye=[-5.1,4.2,15.4],finishAim=[-2.55,.90,-1.4];
  const finishV=sub(finishEye,finishAim),finishDist=Math.hypot(...finishV);
  const finishAz=Math.atan2(finishV[0],finishV[2])+2*Math.PI,finishEl=Math.asin(finishV[1]/finishDist);
  function pose(t){
    const lift=ease(t,0,141),land=ease(t,descentAt,315);
    const lastAz=startAz+.015*t/60;
    const d0=Math.hypot(16.1,3.2+.3*Math.sin(lastAz)),el0=Math.atan2(3.2+.3*Math.sin(lastAz),16.1);
    const aim=mix(mix(outset,orbitAxis,ease(t,0,39)),finishAim,land);
    // Preserve the old orbit velocity at the cut. Yaw has nonzero velocity as the letters arrive.
    const az=lastAz+(finishAz-lastAz)*ease(t,1,315)+.013*Math.max(0,t-315)/60*ease(t,315,353);
    const el=el0+(Math.PI/2-el0)*lift+(finishEl-Math.PI/2)*land;
    const dist=d0*Math.pow(overheadDistance/d0,lift)*Math.pow(finishDist/overheadDistance,land);
    const flat=normal(az),f=add(mul(flat,-Math.cos(el)),mul(up,-Math.sin(el)));
    return {eye:sub(aim,mul(f,dist)),f,right:axis(az),up:add(mul(flat,-Math.sin(el)),mul(up,Math.cos(el))),
      fov:73-8*lift+2*land,aim};
  }
  const top=pose(assembly),titleCenter=[orbitAxis[0],10,orbitAxis[2]];
  const emWorld=(top.eye[1]-titleCenter[1])*2*Math.tan(top.fov*Math.PI/360)/W;
  const toWorld=(x,y)=>add(titleCenter,add(mul(top.right,(x-960)*emWorld),mul(top.up,(540-y)*emWorld)));
  const glyphs=[];let idx=0;
  for(const [row,cx,cy,size,advance] of [['告别相对性',743,451,104,117],['非惯性门的直觉',1080,602,139,149],['第六节',575,342,56,66]]){
    Array.from(row).forEach((ch,j)=>{
      const i=idx++,angle=(i*137.50776+28)*Math.PI/180;
      const speed=(17.5+(i%4)*1.4)*Math.min(1,size/85);
      const target=toWorld(cx+(j-(row.length-1)/2)*advance,cy);
      const velocity=add(mul(top.right,Math.cos(angle)*speed*emWorld),mul(top.up,Math.sin(angle)*speed*emWorld));
      // Glyph centres and their two printed axes stay in inertial world coordinates.
      glyphs.push({ch,target,velocity,size});
    });
  }
  const proj=(p,c)=>{
    const r=sub(p,c.eye),z=dot(r,c.f);
    if(z<.1)return null;
    const s=960/Math.tan(c.fov*Math.PI/360)/z;
    return [960+s*dot(r,c.right),540-s*dot(r,c.up)];
  };
  function historyPoint(g,t,c){
    return proj(add(g.target,mul(g.velocity,t-assembly)),c);
  }
  function trails(t){
    // Sample past inertial positions in the camera axes that existed at emission.
    // Reprojecting them all through the present camera would instead give straight rays.
    const life=49, spacing=1;
    const intensity=1-.85*ease(t,descentAt,descentAt+47);
    const history=[];
    for(let age=life;age>=0;age-=spacing)history.push({age,t:t-age,c:pose(t-age)});
    ink.save();ink.lineCap='round';
    for(const g of glyphs){
      let last=null;
      for(const h of history){
        const p=historyPoint(g,h.t,h.c),u=1-h.age/life;
        if(p&&last&&Math.abs(last[0]-p[0])+Math.abs(last[1]-p[1])<350){
          ink.lineWidth=1.2+3.05*u;
          ink.strokeStyle='rgba(255,247,224,'+(.85*u**.64*intensity)+')';
          ink.beginPath();ink.moveTo(...last);ink.lineTo(...p);ink.stroke();
        }
        last=p;
      }
    }
    ink.restore();
  }
  function print(t,c){
    const wash=ease(t,65,130)*(1-ease(t,187,245));
    if(wash){ink.fillStyle='rgba(12,24,38,'+.49*wash+')';ink.fillRect(0,0,W,H);}
    if(t<38||t>=256)return;
    ink.save();
    ink.globalAlpha=ease(t,38,56)*(1-ease(t,224,256));
    trails(t);
    for(const g of glyphs){
      const p=add(g.target,mul(g.velocity,t-assembly)),o=proj(p,c);
      if(!o||o[0]<-180||o[0]>2100||o[1]<-180||o[1]>1260)continue;
      const x=proj(add(p,mul(top.right,emWorld)),c),y=proj(sub(p,mul(top.up,emWorld)),c);
      if(!x||!y)continue;
      ink.save();ink.transform(x[0]-o[0],x[1]-o[1],y[0]-o[0],y[1]-o[1],o[0],o[1]);
      ink.font='700 '+g.size+'px "Microsoft YaHei"';ink.textAlign='center';ink.textBaseline='middle';
      ink.lineJoin='round';ink.lineWidth=2.4;ink.strokeStyle='rgba(17,26,37,.56)';
      ink.shadowColor='rgba(8,20,31,.70)';ink.shadowOffsetY=3*scale;ink.shadowBlur=6*scale;
      ink.strokeText(g.ch,0,0);ink.shadowColor='transparent';ink.fillStyle='#fffaf0';ink.fillText(g.ch,0,0);ink.restore();
    }
    ink.restore();
  }
  const plate=document.createElement('canvas');plate.width=width;plate.height=height;
  const background=plate.getContext('2d',{alpha:false});
  async function expose(id,t,c,weight){
    await scene(id);
    camera.reset({chart:0,pair:0,q:c.eye},c.f,c.up);
    camera.coordinateTime=id==='old'?filmTime(2856+t):18+(t-assembly)*.074;
    camera.properTime=camera.coordinateTime;settings.fov=c.fov;draw(view,true);
    background.globalAlpha=weight;background.drawImage(canvas,0,0);
  }
  window.sixFrame=async k=>{
    const t=tau(k),c=pose(t),newWeight=ease(t,descentAt,descentAt+26);
    if(newWeight<1)await expose('old',t,c,1);
    if(newWeight>0)await expose('new',t,c,newWeight);
    ink.setTransform(1,0,0,1,0,0);ink.drawImage(plate,0,0);
    const blur=7*scale*ease(t,76,142)*(1-ease(t,descentAt+20,262));
    if(blur>.05){
      ink.filter='blur('+blur+'px)';ink.drawImage(plate,0,0);ink.filter='none';
    }
    ink.setTransform(scale,0,0,scale,0,0);print(t,c);
    return film.toDataURL('image/jpeg',.975).split(',')[1];
  };
  await scene('new');
  const state=getState(),tr=geometry.proper.tracks[0];
  for(const t of [-15,0,6,40]){
    const m=tr.centerAt(t);
    if(Math.hypot(...sub(m.z.slice(1),mouths[0].center))>1e-7||
       Math.hypot(...sub(m.F[2].slice(1),up))>1e-6||
       Math.abs(m.w[1]-spin)>1e-7)throw Error('A spin check failed');
  }
  const crossing=proj(ground.position,top);
  if(Math.hypot(crossing[0]-W/2,crossing[1]-H/2)>1e-7)throw Error('Quadrant crossing is not centred');
  return {crossing,orbitAxis,descentAt,params:state.params,mouths:state.mouths,objects:state.objects,spin,kept:objects.map(o=>o.id),removed:['loopClock','mouth2','mouth3'],
    assemblyFrame:slowAt,slowFrames:slowEnd-slowAt,slowRate:slow,renderer:state.render.renderer};
};

