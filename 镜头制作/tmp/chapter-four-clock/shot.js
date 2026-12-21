window.startReturn=async function(scene,prior){
  cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
  const base=structuredClone(scene);
  Object.assign(base.settings,{doppler:true,colorShift:true,fogDistance:0,transferEnabled:false,budget:512});
  base.params={R:2,a:.3,h:.12};
  base.mouths=base.mouths.slice(0,2);
  base.mouths.forEach((m,i)=>{
    m.center=[i?3.75:-3.75,0,0];
    m.basis=i?[[-1,0,0],[0,1,0],[0,0,-1]]:[[1,0,0],[0,1,0],[0,0,1]];
  });
  base.objects=base.objects.filter(o=>o.id==='ground');
  const velocity=base.mouths[0].basis[2].map(component=>.25*component);
  const boosted=structuredClone(base);
  // Both centres lie at z=0, so this boost leaves their T=0 centres and clocks unchanged.
  for(const mouth of boosted.mouths) mouth.velocity=velocity.slice();
  const angularRate=19*Math.PI/180/665;
  const initialAngle=10*Math.PI/180+angularRate;
  const startEye=[14*Math.sin(initialAngle),2.05,14*Math.cos(initialAngle)];
  const startTime=6.24*(666-465)/60;
  const mouthB=boosted.mouths[1];
  // Match the centre event on the incoming past light cone at the edit.
  const retardedTime=startTime-Math.hypot(...startEye.map((x,i)=>x-mouthB.center[i]));
  const stopEvent=PortalMotion.boost([retardedTime,...mouthB.center],velocity);
  mouthB.center=stopEvent.slice(1);
  mouthB.clock=retardedTime-stopEvent[0];
  mouthB.velocity=[0,0,0];

  const centreA=base.mouths[0].center;
  const relativeX=startEye[0]-centreA[0], relativeZ=startEye[2];
  const radius=Math.hypot(relativeX,relativeZ);
  const initialBearing=Math.atan2(relativeX,relativeZ);
  const cube=[-3.90,-.32,26.803453649];
  boosted.objects.push({id:'sweptCube',type:'box',name:'被扫过的立方体',chart:0,position:cube,velocity:[0,0,0],angles:[0,0,0],size:[.43,.43,.43],time:0,proper:0,style:0,color:[1,.59,.13]});
  setScene(boosted);
  const C=PortalStudioCore, restVelocity=[1,0,0,0];
  const bearing=initialBearing+angularRate*277;
  const initialEye=[centreA[0]+radius*Math.sin(bearing),2.05,radius*Math.cos(bearing)];
  const oldAim=[centreA[0]*.62,.28,0], oldForward=C.unit(C.sub(oldAim,initialEye));
  const origin=PortalMotion.boost([startTime+6.24*277/60,...initialEye],velocity);
  const startPos=origin.slice(1), dt=.104;
  const nextEye=[centreA[0]+radius*Math.sin(bearing+angularRate),2.05,radius*Math.cos(bearing+angularRate)];
  const nextEvent=PortalMotion.boost([startTime+6.24*278/60,...nextEye],velocity);
  const initialDrift=C.sub(nextEvent.slice(1),startPos);
  const parked=C.add(cube,[0,.78,3.6]);
  const approach=245, look=[0,-Math.sin(Math.PI/60),-Math.cos(Math.PI/60)];
  camera.reset({chart:0,pair:0,q:parked},look,[0,1,0]);
  const parkedAxes=C.snapshot(camera).E;
  const beginTime=origin[0]+approach*dt;
  const ease=u=>u*u*u*(10+u*(-15+6*u));
  // Align complete exit with the requested 09:51:36 edit.
  function exitPose(n){
    const time=origin[0]+dt*n+3.4*ease(Math.max(0,Math.min(1,(n-400)/218)));
    const result=geometry.advance4({chart:0,pair:0,q:parked},beginTime,restVelocity,time-beginTime,parkedAxes);
    if(!result.ok)throw Error('穿门失败 '+n);
    return {state:result.state,coordinateTime:result.time,U:result.k,E:result.vectors,mode:'static'};
  }
  const changeFrame=618;
  const departure=exitPose(changeFrame+1);
  if(departure.state.chart!==0)throw Error('转场开始时尚未出门');
  const phase=(frame,length)=>Math.min(1,Math.max(0,frame/length));
  function lookback(frame){
    const elapsedTime=frame*dt;
    const u=phase(frame,218), advance=ease(u);
    const side=ease(phase(frame,178));
    const rise=ease(phase(frame,196));
    // Match the incoming worldline tangent and ease to rest at the end.
    const carry=u*(1-u)**3*(1+3*u);
    const position=C.add(departure.state.q,[
      6.3*side,3.25*rise,-11.9*advance-.25*dt*218*carry
    ]);
    // Start tracking the cube during the pass. Gradually include B in the final composition.
    const q=phase(frame-180,72);
    const trackingFrame=frame<=180?frame:180+72*(q-2.5*q**4+3*q**5-q**6);
    const observedTime=trackingFrame*dt;
    const cubeAhead=[3.6,-.32,departure.state.q[2]-3.6-.25*observedTime];
    const group=C.mix(cubeAhead,mouthB.center,.35*advance);
    const aim=C.add(group,[0,.65*(1-ease(phase(frame,86))),0]);
    const towards=C.unit(C.sub(aim,position));
    const forward=C.unit(C.mix(look,towards,ease(phase(frame,68))));
    camera.reset({chart:0,pair:0,q:position},forward,[0,1,0]);
    const pose=C.snapshot(camera);
    const settle=ease(phase(frame,100)),motion=[0,0,-.25*(1-settle)];
    pose.U=PortalMotion.boost(restVelocity,motion);
    pose.E=pose.E.map(axis=>PortalMotion.boost(axis,motion));
    pose.coordinateTime=departure.coordinateTime+elapsedTime;
    return pose;
  }
  const last=lookback(254);
  C.install(camera,last);
  const rightForward=camera._restDirections()[2];
  const leftPosition=C.add(cube,[-7.4,4.4,8.1]);
  const leftAim=C.add(cube,[-.4,.75,-.35]);
  const makeView=(pose,fov)=>({spec:{},track:{sample:()=>pose},fov});
  const film=document.createElement('canvas');
  film.width=1920;film.height=1080;
  const mixCtx=film.getContext('2d',{alpha:false});
  const split=(left,right,framing)=>{
    window.filmRenderViews({views:[left,right],shot:{layout:{axis:'horizontal',keys:[{t:0,framing}]}}},0,0);
  };
  const marks={question:673,replay:990,verdict:1506,end:1849};
  const ramp=(x,n)=>ease(phase(x,n));
  const slowDistance=(f,span,initial=.111,final=.006)=>{
    const u=phase(f,span);
    return final*f+(initial-final)*span*(u-2.5*u**4+3*u**5-u**6);
  };
  function marker(kind,amount){
    if(amount<=0)return;
    const ctx=mixCtx;
    ctx.save();ctx.translate(960,505);ctx.scale(.91+.09*amount,.91+.09*amount);
    ctx.globalAlpha=amount;ctx.lineJoin='round';ctx.lineCap='round';
    const path=new Path2D();
    if(kind==='?'){
      ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='bold 305px Arial';
      ctx.strokeStyle='#182029';ctx.lineWidth=12;ctx.strokeText('?',0,8);
      ctx.fillStyle='white';ctx.fillText('?',0,8);
    }else{
      if(kind==='yes'){path.moveTo(-106,1);path.lineTo(-33,73);path.lineTo(112,-78);}
      else{path.moveTo(-76,-76);path.lineTo(76,76);path.moveTo(76,-76);path.lineTo(-76,76);}
      for(const [color,width] of [['#1d252b',45],['#ffffff',38],[kind==='yes'?'#17ad56':'#df383d',24]]){
        ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke(path);
      }
    }
    ctx.restore();
  }
  function energyLabels(a,time,ink,p){
    if(ink<=0&&p<=0)return;
    const ctx=mixCtx;ctx.save();ctx.lineJoin='round';ctx.lineCap='round';
    ctx.globalAlpha=ink;ctx.fillStyle='#fff5de';ctx.strokeStyle='#17222a';ctx.lineWidth=6;
    ctx.font='600 40px "Microsoft YaHei"';ctx.strokeText('门框静能',54,84);ctx.fillText('门框静能',54,84);
    ctx.font='italic 46px Cambria, Georgia';ctx.strokeText('E₀ < 0',232,85);ctx.fillText('E₀ < 0',232,85);
    // Anchor p at the retarded image of A in the left camera, along the negative lab z-axis.
    C.install(camera,a);const axes=camera._restDirections(),eye=a.state.q;
    const delta=C.sub(C.add(centreA,C.mul(velocity,time)),eye);
    const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
    const dv=dot(delta,velocity),iv=1-dot(velocity,velocity);
    const delay=(Math.sqrt(dv*dv+iv*dot(delta,delta))-dv)/iv;
    const anchor=C.add(centreA,C.mul(velocity,time-delay));
    anchor[1]+=.65;
    const project=x=>{
      const q=C.sub(x,eye),scale=480/Math.tan(28*Math.PI/180)/dot(q,axes[2]);
      return [480+scale*dot(q,axes[0]),540-scale*dot(q,axes[1])];
    };
    const [x,y]=project(anchor),end=project(C.add(anchor,[0,0,-1]));
    const len=Math.hypot(end[0]-x,end[1]-y),dx=(end[0]-x)/len,dy=(end[1]-y)/len;
    const ex=x+185*dx,ey=y+185*dy;
    ctx.globalAlpha=p;const arrow=new Path2D();arrow.moveTo(x,y);arrow.lineTo(ex,ey);
    arrow.moveTo(ex-25*dx+12*dy,ey-25*dy-12*dx);arrow.lineTo(ex,ey);arrow.lineTo(ex-25*dx-12*dy,ey-25*dy+12*dx);
    ctx.strokeStyle='#18232a';ctx.lineWidth=13;ctx.stroke(arrow);ctx.strokeStyle='#ffd478';ctx.lineWidth=6;ctx.stroke(arrow);
    ctx.font='italic bold 51px Cambria, Georgia';ctx.strokeStyle='#17222a';ctx.lineWidth=7;ctx.fillStyle='#ffd478';
    ctx.strokeText('p',ex+10,ey-22);ctx.fillText('p',ex+10,ey-22);ctx.restore();
  }
  const first=38329,stop=38663-first,release=38974-first,landing=39174-first,end=39413-first;
  const startTime4=81+.111*516+slowDistance(343,66);
  const frozenTime=startTime4+.006*stop;
  const scaleClock=.24,size=1.52*scaleClock;
  const clockPos=[9.2,-3.5+size,-17.8];
  const closeEye=C.add(clockPos,C.mul([.32,1.04,7.25],scaleClock));
  const face=C.add(clockPos,[0,0,size]);
  const clock={...structuredClone(scene.objects.find(o=>o.id==='clock1')),id:'chapterClock',name:'第四节方块钟',
    position:clockPos,size:[size,size,size],velocity:[0,0,0],angles:[0,0,0],chart:0,time:0,
    proper:12.30+Math.hypot(...C.sub(face,closeEye))-frozenTime,color:[.94,.72,.29]};
  boosted.objects.push(clock);
  const reset=structuredClone(base);
  reset.objects.push(structuredClone(clock));
  reset.mouths.forEach((m,i)=>{
    m.center=[i?-3.75:3.75,0,1.65];
    m.basis=i?[[1,0,0],[0,1,0],[0,0,1]]:[[-1,0,0],[0,1,0],[0,0,-1]];
    m.velocity=[0,0,0];m.clock=0;
  });
  let which=null;
  const towardB=C.unit(C.sub(mouthB.center,last.state.q));
  const bForward=C.unit(C.mix(rightForward,towardB,.15));
  const yaw=v=>Math.atan2(v[0],-v[2]),pitch=v=>Math.asin(v[1]);
  const closeDirection=C.unit(C.sub(face,closeEye));
  const yawClose=yaw(closeDirection)-.245,pitchClose=pitch(closeDirection)+.025;
  const finalEye=[0,2.05,-12.9],finalDirection=C.unit(C.sub([0,.25,1.65],finalEye));
  const angleMix=(a,b,t)=>a+t*Math.atan2(Math.sin(b-a),Math.cos(b-a));
  function cameraPose(k,time){
    const approach=ramp(k-61,204),travel=ramp(k-84,183);
    const back=ramp(k-release-24,landing-release-24),pan=ramp(k-release-23,landing-release-27);
    const y=angleMix(angleMix(yaw(bForward),yawClose,approach),-Math.PI,pan);
    const p=C.mix(C.mix(pitch(bForward),pitchClose,approach),pitch(finalDirection),pan);
    const eye=C.mix(C.mix(last.state.q,closeEye,travel),finalEye,back);
    const v=[Math.sin(y)*Math.cos(p),Math.sin(p),-Math.cos(y)*Math.cos(p)];
    camera.reset({chart:0,pair:0,q:eye},v,[0,1,0]);const pose=C.snapshot(camera);
    pose.coordinateTime=time;pose.properTime=time;return pose;
  }
  function leftPose(time){
    const follow=Math.max(0,time-116),ahead=.24*(follow-5*(1-Math.exp(-follow/5)));
    camera.reset({chart:0,pair:0,q:leftPosition},C.unit(C.sub(C.add(leftAim,[0,0,ahead]),leftPosition)),[0,1,0]);
    const a=C.snapshot(camera);a.coordinateTime=time;a.properTime=time;return a;
  }
  const freezeCanvas=document.createElement('canvas');freezeCanvas.width=1920;freezeCanvas.height=1080;
  const fx=freezeCanvas.getContext('webgl2',{alpha:false,antialias:false,preserveDrawingBuffer:true});
  const program=fx.createProgram();
  for(const [type,source] of [[fx.VERTEX_SHADER,`#version 300 es
  in vec2 vertex;out vec2 uv;void main(){uv=vertex*.5+.5;gl_Position=vec4(vertex,0,1);}`],
    [fx.FRAGMENT_SHADER,`#version 300 es
  precision highp float;
  uniform sampler2D picture;uniform vec2 center;uniform float age,amount;
  in vec2 uv;out vec4 color;
  float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
  float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
  vec2 eddy(vec2 p){return vec2(noise(p),noise(p+vec2(17.4,-9.3)))*2.-1.;}
  vec3 src(vec2 p){return texture(picture,clamp(p,.001,.999)).rgb;}
  float luma(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
  void main(){
    vec2 asp=vec2(1.77778,1.),q=(uv-center)*asp;
    float d=length(q),theta=atan(q.y,q.x),t=max(0.,age);
    vec2 radial=q/max(.001,d),tanVec=vec2(-radial.y,radial.x);
    // Two successive masks, separated by ten frames at 24 fps, like the reference.
    float variation=.053*sin(5.*theta+1.)+.029*sin(11.*theta)+.048*(noise(q*4.+.18)-.5);
    float front=-.15+1.93*clamp(t/27.,0.,1.)+variation;
    float echo=-.16+1.95*clamp((t-24.)/29.,0.,1.)+.65*variation;
    float z=front-d,z2=echo-d;
    float inside=smoothstep(-.025,.030,z),behind=smoothstep(-.055,.04,z2);
    float band=exp(-z*z/.020),tail=exp(-z2*z2/.017);
    float churn=smoothstep(-.15,.12,z)*(1.-smoothstep(.0,.56,z2));
    float load=age<0.?smoothstep(-10.,0.,age):exp(-t/15.);
    float spring=.055*load+.04*sin(t*.27)*exp(-t/19.);
    vec2 rip=radial*(.14*band-.093*tail+.038*sin(z*24.)*churn);
    rip+=tanVec*(.052*band*sin(5.*theta+t*.12)+.045*churn*sin(d*9.-t*.11));
    vec2 flow=eddy(q*4.7+vec2(t*.027,-t*.024))+.33*eddy(q*13.-t*.021);
    vec2 sampleUV=center+(q*(1.-spring)+rip+.047*flow*churn)/asp;
    vec2 rgbOffset=(radial*.010+flow*.007)/asp*(band+.65*tail);
    vec3 c=src(sampleUV);c.r=src(sampleUV+rgbOffset).r;c.b=src(sampleUV-rgbOffset).b;
    float l=luma(c);
    float diff=abs(luma(src(sampleUV+vec2(.0022,0)))-l)+abs(luma(src(sampleUV+vec2(0,.0032)))-l);
    float line=smoothstep(.022,.15,diff);
    // Invert scene channels within the first mask. Edges and moving ground carry the distortion.
    vec3 neg=clamp((1.-c.brg-.46)*1.52+.5,0.,1.);
    neg=mix(neg,vec3(.19,.035,.29),.16);
    neg=mix(neg,vec3(.98,.89,.57),line*.68);
    vec3 cold=mix(vec3(l)*vec3(.65,.87,1.04),c,.16);
    cold=mix(cold,cold*vec3(.60,.80,.94),line*.52);
    cold*=mix(.39,.94,smoothstep(.08,.68,uv.x));
    vec3 graded=mix(c,neg,inside*amount);
    graded=mix(graded,cold,behind*amount);
    float accent=(band*.40+tail*.23)*(.35+.65*line);
    graded=mix(graded,vec3(.99,.90,.66),min(1.,accent*amount));
    float fracture=exp(-pow((t-9.)/2.6,2.))*inside*.75;
    graded=mix(graded,mix(vec3(.11,.035,.18),vec3(1.,.91,.68),smoothstep(.22,.68,1.-l)),fracture);
    color=vec4(graded,1.);
  }`]]){
    const shader=fx.createShader(type);fx.shaderSource(shader,source);fx.compileShader(shader);
    if(!fx.getShaderParameter(shader,fx.COMPILE_STATUS))throw Error(fx.getShaderInfoLog(shader));
    fx.attachShader(program,shader);
  }
  fx.linkProgram(program);if(!fx.getProgramParameter(program,fx.LINK_STATUS))throw Error(fx.getProgramInfoLog(program));
  fx.useProgram(program);
  const buf=fx.createBuffer();fx.bindBuffer(fx.ARRAY_BUFFER,buf);fx.bufferData(fx.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),fx.STATIC_DRAW);
  const attr=fx.getAttribLocation(program,'vertex');fx.enableVertexAttribArray(attr);fx.vertexAttribPointer(attr,2,fx.FLOAT,false,0,0);
  const tex=fx.createTexture();fx.bindTexture(fx.TEXTURE_2D,tex);
  for(const pname of [fx.TEXTURE_MIN_FILTER,fx.TEXTURE_MAG_FILTER])fx.texParameteri(fx.TEXTURE_2D,pname,fx.LINEAR);
  for(const pname of [fx.TEXTURE_WRAP_S,fx.TEXTURE_WRAP_T])fx.texParameteri(fx.TEXTURE_2D,pname,fx.CLAMP_TO_EDGE);
  fx.pixelStorei(fx.UNPACK_FLIP_Y_WEBGL,true);
  const u=n=>fx.getUniformLocation(program,n);
  let cachedFrozen=false;
  function title(k){
    const alpha=ramp(k-stop-33,29)*(1-ramp(k-release+1,62));
    if(alpha<=0)return;
    const ctx=mixCtx;ctx.save();ctx.globalAlpha=alpha;ctx.textAlign='left';ctx.textBaseline='alphabetic';
    ctx.shadowColor='rgba(4,10,19,.8)';ctx.shadowBlur=9;ctx.shadowOffsetY=2;
    function word(text,x,y,font,color){
      ctx.font=font+' "Microsoft YaHei", sans-serif';ctx.fillStyle=color;ctx.fillText(text,x,y);
    }
    word('第四节',218,287,'500 52px','#f4f8fa');
    word('不唯一的',145,526,'bold 97px','#ffffff');
    word('动量',552,430,'500 61px','#d7e5ec');
    word('时间',565,526,'bold 93px','#ffffff');
    word('能量',630,616,'500 61px','#d7e5ec');
    word('——洛伦兹和乐',307,760,'500 65px','#f6f9fa');
    ctx.restore();
  }
  window.returnFrame=k=>{
    const settled=k>=release+16,target=settled?reset:boosted;
    if(which!==target){setScene(target);which=target;cachedFrozen=false;}
    const time=k<stop?startTime4+.006*k:k<release?frozenTime:frozenTime+(k-release)*.017;
    const edge=Math.round(960*(1-ramp(k-32,80)));
    const fov=C.mix(C.mix(57,78,ramp(k-32,80)),62,ramp(k-125,132))+4*ramp(k-release-24,165);
    const frozen=k>=stop&&k<release;
    let origin=[.715,.492];
    if(!frozen||!cachedFrozen){
      window.energyInk=1-ramp(k-4,54);
      const a=edge?leftPose(time):null,b=cameraPose(k,time);
      if(edge){
        C.install(camera,a);settings.fov=56;
        draw({rect:[0,0,edge,1080],origin:[edge-960,0],size:[960,1080]},true);
      }
      C.install(camera,b);settings.fov=fov;
      draw({rect:[edge,0,1920-edge,1080],origin:[edge,0],size:[1920-edge,1080]},true);
      if(edge){
        mixCtx.drawImage(canvas,0,0);
        mixCtx.fillStyle='rgba(255,255,255,'+(.85*(1-ramp(k-32,80)))+')';mixCtx.fillRect(edge-1,0,2,1080);
        if(k<60){mixCtx.save();mixCtx.translate(edge-960,0);energyLabels(a,time,window.energyInk,1-ramp(k-1,35));mixCtx.restore();}
        marker('no',1-ramp(k,24));
      }
      if(k>=stop-10&&k<release+69){
        fx.bindTexture(fx.TEXTURE_2D,tex);fx.texImage2D(fx.TEXTURE_2D,0,fx.RGB,fx.RGB,fx.UNSIGNED_BYTE,canvas);
        if(frozen)cachedFrozen=true;
      }
    }
    if(k>=stop-10&&k<release+69){
      const age=k-stop;
      fx.uniform2f(u('center'),origin[0],origin[1]);
      fx.uniform1f(u('age'),age);
      fx.uniform1f(u('amount'),1-ramp(k-release,66));fx.drawArrays(fx.TRIANGLES,0,3);
      mixCtx.drawImage(freezeCanvas,0,0);title(k);
    }else if(!edge)mixCtx.drawImage(canvas,0,0);
    window.frameDiagnostics={k,time,edge,angle:yawClose};
    return film.toDataURL('image/jpeg',.975).split(',')[1];
  };
  return {frames:end,firstFrame:first,stop,release,landing,clock:clock.proper};
};

