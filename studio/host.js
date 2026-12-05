// Embedded inside the existing host closure; keep all scene mutations here.
function createPortalStudio(){
  const C=PortalStudioCore,D=PortalDiagram,overlay=$('studioCanvas'),ctx=overlay.getContext('2d');
  const frozen=document.createElement('canvas'),frozenCtx=frozen.getContext('2d');
  const composite=document.createElement('canvas'),out=composite.getContext('2d');
  let currentIndex=-1,currentSceneKey='',renderKey='',compiled=[],source=null,baseScene=null,activeLayout=null,pen=null,frozenActive=false;
  const api={timeline:null,time:0,total:0,playing:false,exporting:false,cancelExport:false,lastError:null};
  const json=x=>JSON.parse(JSON.stringify(x));
  const minimal=s=>({params:json(s.params),mouths:json(s.mouths),objects:json(s.objects),camera:json(s.camera),settings:json(s.settings)});
  function sceneCapture(){return {params:{...params},geometry,objects:sceneObjects,segments:bodySegments,summary:sceneSummary,texture:objectTextureData,settings:{...settings},camera:C.snapshot(camera)};}
  function installScene(s){params={...s.params};geometry=s.geometry;camera.geometry=geometry;mouthConfigs=json(geometry.mouths);sceneObjects=s.objects;bodySegments=s.segments;sceneSummary=s.summary;objectTextureData=s.texture;objectsDirty=true;Object.assign(settings,s.settings,{tint:false});syncLightUI();}
  function status(message){if($('studioStatus'))$('studioStatus').textContent=message;}
  function resolveScene(base,patch={}){return {...json(base),...json(patch),params:{...base.params,...patch.params},settings:{...base.settings,...patch.settings},camera:patch.camera?json(patch.camera):json(base.camera)};}
  function transitionScene(record,t){const base=record.input;
    if(!record.transitionKeys){let previous=json(base);record.transitionKeys=(record.shot.sceneKeys||[{t:0}]).map(k=>{
      const state={params:{...previous.params,...k.params},mouths:previous.mouths.map((m,i)=>({...m,...k.mouths?.[i]})),objects:previous.objects.map(o=>({...o,...k.objects?.find(p=>p.id===o.id)})),t:k.t,ease:k.ease};previous=state;return state;
    });}
    const keys=record.transitionKeys,span=C.span(keys,t),[a,b,u0]=span,u=C.ease(u0,a.ease);
    const next=json(base);for(const k of ['R','a','h'])next.params[k]=C.mix(a.params?.[k]??base.params[k],b.params?.[k]??a.params?.[k]??base.params[k],u);
    next.mouths=base.mouths.map((m,i)=>{const p=a.mouths?.[i]||m,q=b.mouths?.[i]||p;
      const B0=p.angles?C.basis(C.quat(p.angles)):p.basis||m.basis,B1=q.angles?C.basis(C.quat(q.angles)):q.basis||B0;
      const angles0=sceneMath.angles(B0),angles1=sceneMath.angles(B1);
      const glue0=PortalGluing.normalize(p.gluing??m.gluing),glue1=PortalGluing.normalize(q.gluing??p.gluing??m.gluing);
      if(i%2===0&&glue0.handedness!==glue1.handedness)throw Error('手性是离散的拼接选择，请在镜头边界切换；布景过渡中可以连续改变转角。');
      const gluing=i%2===0?{twist:C.mix(glue0.twist,glue1.twist,u),handedness:glue0.handedness}:undefined;
      return {...m,gluing,center:C.mix(p.center||m.center,q.center||p.center||m.center,u),basis:C.basis(C.slerp(C.quat(angles0),C.quat(angles1),u)),velocity:C.mix(p.velocity||m.velocity,q.velocity||p.velocity||m.velocity,u),clock:C.mix(p.clock??m.clock??0,q.clock??p.clock??m.clock??0,u)};
    });
    next.objects=base.objects.map(o=>{const p=a.objects?.find(x=>x.id===o.id)||{},q=b.objects?.find(x=>x.id===o.id)||p,n={...o};for(const name of ['position','angles','size','color','velocity'])n[name]=C.mix(p[name]||o[name],q[name]||p[name]||o[name],u);return n;});return next;
  }
  function applyTransition(record,t){const next=transitionScene(record,t);params=next.params;mouthConfigs=next.mouths;geometry=makeGeometry(params);camera.geometry=geometry;studioTransition=true;
    try{rebuildObjects(next.objects);}finally{studioTransition=false;}Object.assign(settings,next.settings,{tint:false});syncLightUI();return next;
  }
  function prepare(input){const saved=minimal(getState()),normalized=C.normalizeDocument(input,saved),items=[];let inherit=normalized.scene;let lastCamera=inherit.camera,lastRay=inherit.settings?.rayMix??inherit.settings?.rayMode??0;let elapsed=0,lastViews=new Map();
    try{
      for(const shot of normalized.timeline.shots){let scene=resolveScene(inherit,shot.scene);if(!shot.scene?.camera&&lastCamera)scene.camera=json(lastCamera);
        Object.assign(scene.settings,C.brightnessRange(scene.settings),{fogDistance:C.fogDistance(scene.settings.fogDistance),tint:false});
        if(Number.isInteger(shot.diagram?.pair)&&shot.diagram.pair>=scene.mouths.length/2)throw Error('小地图指定的门对不存在');
        const record={shot,input:scene,start:elapsed,end:elapsed+shot.duration,rate:C.timeScale(shot.timeScale??scene.settings?.timeScale)};
        const target=scene.settings?.rayMode??lastRay,fade=scene.settings?.rayTransition??1;
        if(!Number.isFinite(fade)||fade<0||fade>30)throw Error('测地线切换时间必须在 0–30 秒内');
        record.rayKeys=(shot.rayModeKeys||(fade>0&&target!==lastRay?[{t:0,value:lastRay},{t:fade,value:target}]:[{t:0,value:target}])).map(k=>({...k,ease:k.ease||'cubic'}));
        if(shot.kind==='transition'){applyTransition(record,0);if(scene.camera)setCamera(scene.camera);}
        else {if(scene.mouths.some(m=>m.motion||m.path||m.acceleration))throw Error('physics 镜头中的门只能惯性运动；连续重新布景请使用 transition.sceneKeys');studioTransition=false;setScene(scene);}
        record.scene=sceneCapture();
        const contentDuration=C.mainTime(shot.duration,shot.diagram,record.rate);
        record.views=(shot.cameras||[shot.camera||{mode:'static',controls:[{t:0,velocity:[0,0,0]}]}]).map(spec=>{
        if(shot.kind==='transition'&&spec.mode==='physical')throw Error('布景过渡请使用静态镜头，真实四速度只用于 physics 段落');
        const previous=!shot.scene?.camera&&spec.id?lastViews.get(spec.id):null;
        const track=C.cameraTrack(previous?.camera||C.snapshot(camera),spec,geometry,contentDuration);
        // Validate an authored same-chart path before playback. Passage through
        // mouths uses controls, which transports state rather than teleporting it.
        if(spec.path&&shot.kind==='physics'){
          let prev=null;for(let frame=0;frame<=Math.ceil(contentDuration*120);frame++){const s=track.sample(Math.min(frame/120,contentDuration));validateCamera(s);
            if(prev&&s.state.chart===0){const delta=C.sub(s.state.q,prev.state.q),k=[s.coordinateTime-prev.coordinateTime,...delta];
              if(geometry.mouths.some((m,i)=>geometry.intersectMouth4(i,prev.state.q,prev.coordinateTime,k,1)))throw Error('相机位置路径跨过门口，请使用 camera.controls 让镜头连续换片');}
            prev=s;
          }
        }
        const fov=spec.fov??(shot.scene?.settings?.fov===undefined?previous?.fov:undefined)??settings.fov;
        return {id:spec.id||'main',spec,track,fov};
        });
        record.track=record.views[0].track;
        lastViews=new Map(record.views.map(v=>[v.id,{camera:v.track.end(),fov:C.value(v.spec.fovKeys,contentDuration,'value',v.fov)}]));
        C.install(camera,record.track.end());if(shot.kind==='transition')applyTransition(record,contentDuration);
        settings.fov=lastViews.get(record.views[0].id).fov;
        lastRay=C.value(record.rayKeys,C.mainTime(shot.duration,shot.diagram),'value',lastRay);settings.rayMix=lastRay;settings.rayMode=record.rayKeys.at(-1).value>=.5?1:0;
        lastCamera=C.snapshot(camera);inherit=minimal(getState());inherit.camera=json(lastCamera);items.push(record);elapsed+=shot.duration;
      }
      return {normalized,items};
    }finally{studioTransition=false;setScene(saved);}
  }
  function validateCamera(s){const chart=s.state.chart,q=s.state.q;
    if(chart===0)for(let i=0;i<geometry.mouths.length;i++){const p=geometry.localPoint(i,q,s.coordinateTime);if(Math.hypot(Math.max(0,Math.hypot(p[0],p[1])-params.R),p[2])<params.a-geometry.eps)throw Error('镜头路径进入门的挖除区域；跨门请使用 controls');}
    if((chart===1||chart===2)&&(Math.hypot(q[0],q[1])>params.R||Math.abs(q[2])>geometry.L))throw Error('相机路径超出所属平直通道；跨片请使用 controls');
  }
  function choose(t){return Math.min(compiled.length-1,Math.max(0,compiled.findIndex(r=>t<r.end)));}
  function displayInfo(){if(!$('studioSeek'))return;$('studioSeek').max=api.total||1;$('studioSeek').value=api.time;$('studioClock').textContent=api.time.toFixed(2)+' / '+api.total.toFixed(2)+' s';$('studioPlay').textContent=api.playing?'暂停分镜':'播放分镜';$('studioDocumentType').textContent=api.timeline?'当前：分镜 · '+api.timeline.shots.length+' 个镜头。保存包含初始场景与完整时间轴。':'当前：场景。保存场景配置与相机状态。';for(const id of ['studioPlay','studioExit','studioSeek','studioRecord','studioPen','studioUndo','studioFullSurface'])$(id).disabled=!api.timeline;$('studioFullSurface').checked=!!compiled[currentIndex]?.shot.diagram?.fullSurface;}
  function sizeCanvases(){const W=canvas.width,H=canvas.height;if(overlay.width!==W||overlay.height!==H){overlay.width=W;overlay.height=H;}if(composite.width!==W||composite.height!==H){composite.width=W;composite.height=H;}return [W,H];}
  function capture(){if(frozen.width!==canvas.width||frozen.height!==canvas.height){frozen.width=canvas.width;frozen.height=canvas.height;}frozenCtx.drawImage(canvas,0,0);}
  // Scissor each pane on the same WebGL framebuffer. Projection at framing=0
  // uses the original full-frame rays; framing=1 centers each independent view.
  function layoutAt(record,local){const t=C.mainTime(local,record.shot.diagram),layout=record.shot.layout;
    return {axis:layout?.axis||'horizontal',framing:C.value(layout?.keys,t,'framing',1),opacity:C.value(layout?.keys,t,'dividerOpacity',1)};
  }
  function renderViews(record,main,local){
    if(resizePending)resize();
    const W=canvas.width,H=canvas.height,n=record.views.length,layout=layoutAt(record,local),primary=C.snapshot(camera),fov=settings.fov;
    try{for(const [i,v] of record.views.entries()){
      C.install(camera,v.track.sample(main));settings.fov=C.value(v.spec.fovKeys,main,'value',v.fov);
      if(n===1){draw();continue;}
      const vertical=layout.axis==='vertical',extent=vertical?H:W,start=Math.round(i*extent/n),end=Math.round((i+1)*extent/n);
      const rect=vertical?[0,H-end,W,end-start]:[start,0,end-start,H];
      draw({rect,origin:[rect[0]*layout.framing,rect[1]*layout.framing],size:[C.mix(W,rect[2],layout.framing),C.mix(H,rect[3],layout.framing)]});
    }}finally{C.install(camera,primary);settings.fov=fov;gl.disable(gl.SCISSOR_TEST);}
  }
  function drawDividers(record,local){if(!record||record.views.length<2)return;const layout=layoutAt(record,local),W=overlay.width,H=overlay.height;
    ctx.save();ctx.globalAlpha=layout.opacity;ctx.fillStyle=record.shot.layout?.dividerColor||'#ffffff';const width=record.shot.layout?.dividerWidth??4,thickness=Math.max(1,Math.round(width*W/1920));
    if(width>0)for(let i=1;i<record.views.length;i++){
      if(layout.axis==='vertical'){const y=Math.round(i*H/record.views.length);ctx.fillRect(0,y-Math.floor(thickness/2),W,thickness);}
      else{const x=Math.round(i*W/record.views.length);ctx.fillRect(x-Math.floor(thickness/2),0,thickness,H);}
    }ctx.restore();
  }
  function compose(diagram,local){const [W,H]=sizeCanvases();ctx.clearRect(0,0,W,H);const actual=D.marker(camera,geometry,diagram?.pair??settings.diagramPair,settings.rayMix??settings.rayMode),s=D.state(diagram,local,actual,params);
    // The overlay owns the frozen background only during a diagram insert.
    if(s.expand>0&&s.freezeBackground)ctx.drawImage(frozen,0,0,W,H);
    drawDividers(api.timeline?compiled[currentIndex]:null,local);
    activeLayout=D.draw(ctx,W,H,s,actual,local);return s;
  }
  function composeFrame(){const [W,H]=sizeCanvases();out.clearRect(0,0,W,H);out.drawImage(frozen,0,0,W,H);out.drawImage(overlay,0,0);return composite;}
  api.load=input=>{if(api.exporting)throw Error('录制期间不能载入另一份分镜');status('正在检查分镜与运动历史…');
    try{const {normalized,items}=prepare(input);source=normalized;baseScene=json(normalized.scene);api.timeline=normalized.timeline;api.total=normalized.duration;compiled=items;api.time=0;api.playing=false;api.lastError=null;currentIndex=-1;renderKey='';currentSceneKey='';paused=true;keys.clear();api.seek(0);status('分镜已载入。空格播放 / 暂停；H 隐藏界面；Esc 返回编辑。');return api.document();}
    catch(e){status('载入失败：'+e.message);throw e;}
  };
  api.document=()=>({version:'portal-studio-1',scene:json(baseScene),timeline:json(api.timeline)});
  api.clear=()=>{api.playing=false;api.timeline=null;compiled=[];currentIndex=-1;renderKey='';paused=true;api.annotate(false);api.clean(false);if(baseScene)setScene(baseScene);if(ready){draw();api.live();}displayInfo();};
  api.seek=(time,force=false)=>{
    if(!api.timeline)return;api.time=C.clamp(Number(time)||0,0,api.total);let index=api.time>=api.total?compiled.length-1:choose(api.time),record=compiled[index],local=api.time-record.start,main=C.mainTime(local,record.shot.diagram,record.rate);
    const rayMix=C.value(record.rayKeys,C.mainTime(local,record.shot.diagram),'value',0);
    const sizeKey=(studioExportSize||[innerWidth,innerHeight]).join('x'),key=index+'|'+main.toFixed(10)+'|'+rayMix.toFixed(10)+'|'+JSON.stringify(layoutAt(record,local))+'|'+sizeKey;
    if(index!==currentIndex){installScene(record.scene);currentIndex=index;currentSceneKey='';renderKey='';}
    if(record.shot.kind==='transition'&&currentSceneKey!==key){applyTransition(record,main);currentSceneKey=key;}
    C.install(camera,record.track.sample(main));camera.geometry=geometry;
    settings.fov=C.value(record.views[0].spec.fovKeys,main,'value',record.views[0].fov);
    settings.rayMix=rayMix;settings.rayMode=record.rayKeys.at(-1).value>=.5?1:0;syncRayModeUI();
    const expanded=record.shot.diagram?.freezeBackground!==false&&D.state(record.shot.diagram,local,D.marker(camera,geometry),params).expand>0;
    if(force||key!==renderKey||resizePending){renderViews(record,main,local);if(expanded||api.exporting)capture();renderKey=key;}
    else if(expanded&&!frozenActive){renderViews(record,main,local);capture();}
    frozenActive=expanded;
    compose(record.shot.diagram,local);displayInfo();syncTimeScaleUI(record.rate,true);syncDiagramPairUI(record.shot.diagram?.pair??settings.diagramPair);return {shot:record.shot.id,time:api.time,localTime:local,mainTime:main,timeScale:record.rate,camera:C.snapshot(camera),cameras:record.views.map(v=>({id:v.id,camera:v.track.sample(main),fov:C.value(v.spec.fovKeys,main,'value',v.fov)})),layout:layoutAt(record,local)};
  };
  api.live=()=>{if(api.timeline)return;compose(null,0);};
  api.tick=dt=>{if(api.exporting)return;try{if(api.playing){api.seek(Math.min(api.total,api.time+Math.max(0,dt)));if(api.time>=api.total)api.pause();}else if(resizePending)api.seek(api.time,true);}catch(e){api.pause();api.lastError=e.message;status('播放停止：'+e.message);api.clean(false);}};
  api.play=()=>{if(!api.timeline)throw Error('请先载入分镜 JSON');if(api.time>=api.total)api.seek(0);api.playing=true;lastFrame=0;keys.clear();displayInfo();};
  api.pause=()=>{api.playing=false;displayInfo();};
  api.setTimeScale=rate=>{C.timeScale(rate);if(api.exporting)throw Error('录制期间不能修改时间倍率');if(!api.timeline)return;const time=api.time,doc=api.document();doc.timeline.shots[currentIndex].timeScale=rate;api.load(doc);api.seek(time);status('已更新当前镜头的时间倍率；影片时长与小图动画时间保持不变。');};
  api.setDisplaySettings=patch=>{if(api.exporting)throw Error('录制期间不能修改显示设置');const time=api.time,doc=api.document();const shot=doc.timeline.shots[currentIndex];shot.scene=shot.scene||{};shot.scene.settings={...shot.scene.settings,...patch};api.load(doc);api.seek(time);};
  api.setDiagramPair=pair=>{if(api.timeline){const record=compiled[currentIndex];record.shot.diagram={...record.shot.diagram,pair};api.seek(api.time);}else api.live();};
  api.clean=v=>{document.body.classList.toggle('filmClean',!!v);};
  api.annotate=v=>{overlay.classList.toggle('annotating',!!v);if($('studioPen'))$('studioPen').classList.toggle('active',!!v);};
  api.getFrame=()=>{if(!frozenActive||!api.timeline){if(api.timeline)api.seek(api.time,true);else draw();capture();}return composeFrame();};
  api.getStatus=()=>({loaded:!!api.timeline,time:api.time,total:api.total,playing:api.playing,exporting:api.exporting,error:api.lastError,shot:compiled[currentIndex]?.shot.id});
  api.addAnnotation=a=>{if(!api.timeline)throw Error('标注前请载入分镜');C.validateAnnotation(a);const shot=compiled[currentIndex].shot;shot.diagram=shot.diagram||{keys:[{t:0,expand:0}]};shot.diagram.annotations=shot.diagram.annotations||[];shot.diagram.annotations.push(json(a));api.seek(api.time);};
  api.undoAnnotation=()=>{compiled[currentIndex]?.shot.diagram?.annotations?.pop();api.seek(api.time);};
  overlay.addEventListener('pointerdown',e=>{if(!overlay.classList.contains('annotating')||!activeLayout||!api.timeline)return;api.pause();const rect=activeLayout.rect,scale=overlay.width/overlay.clientWidth,x=e.offsetX*scale,y=e.offsetY*scale;if(x<rect.x||x>rect.x+rect.w||y<rect.y||y>rect.y+rect.h)return;overlay.setPointerCapture(e.pointerId);pen={id:e.pointerId,rect,points:[[(x-rect.x)/rect.w,(y-rect.y)/rect.h]]};});
  overlay.addEventListener('pointermove',e=>{if(!pen||pen.id!==e.pointerId)return;const scale=overlay.width/overlay.clientWidth,p=[C.clamp((e.offsetX*scale-pen.rect.x)/pen.rect.w),C.clamp((e.offsetY*scale-pen.rect.y)/pen.rect.h)];pen.points.push(p);ctx.strokeStyle=$('studioPenColor').value;ctx.lineWidth=2;const a=pen.points.at(-2);ctx.beginPath();ctx.moveTo(pen.rect.x+a[0]*pen.rect.w,pen.rect.y+a[1]*pen.rect.h);ctx.lineTo(pen.rect.x+p[0]*pen.rect.w,pen.rect.y+p[1]*pen.rect.h);ctx.stroke();});
  const finishPen=()=>{if(pen?.points.length>1){const record=compiled[currentIndex],local=api.time-record.start;api.addAnnotation({space:'screen',start:Math.max(0,local-.6),drawDuration:Math.min(.6,local),color:$('studioPenColor').value,width:3,points:pen.points});}pen=null;};overlay.addEventListener('pointerup',finishPen);overlay.addEventListener('pointercancel',()=>{pen=null;api.seek(api.time);});
  api.exportVideo=async(options={})=>{
    if(!api.timeline)throw Error('请先载入分镜 JSON');if(api.exporting)throw Error('已经在导出');
    if(typeof VideoEncoder==='undefined')throw Error('当前浏览器不支持 WebCodecs 视频编码，请使用支持 WebCodecs 的 Edge / Chrome。');
    const width=options.width||api.timeline.width,height=options.height||api.timeline.height,fps=options.fps||api.timeline.fps;
    if(![width,height,fps].every(Number.isInteger)||width<64||height<64||width>4096||height>4096||fps<1||fps>120)throw Error('无效导出尺寸或帧率');
    const config={codec:'vp8',width,height,framerate:fps,bitrate:options.bitrate||Math.max(2000000,width*height*fps*.16),latencyMode:'quality'};
    if(!(await VideoEncoder.isConfigSupported(config)).supported)throw Error('当前浏览器不支持这一 VP8 编码配置');
    const start=options.start??0,end=options.end??api.total;if(!(start>=0&&end>start&&end<=api.total))throw Error('无效录制时间范围');
    const previous={time:api.time,clean:document.body.classList.contains('filmClean')},chunks=[];let encoder,error=null,bytes=0;api.pause();api.exporting=true;api.cancelExport=false;api.clean(true);api.annotate(false);studioExportSize=[width,height];resizePending=true;
    try{
      encoder=new VideoEncoder({output:chunk=>{const data=new Uint8Array(chunk.byteLength);chunk.copyTo(data);chunks.push({timestamp:chunk.timestamp,key:chunk.type==='key',data});bytes+=data.length;},error:e=>{error=e;}});encoder.configure(config);
      const count=Math.ceil((end-start)*fps);
      for(let i=0;i<count;i++){
        if(api.cancelExport)throw Error('录制已取消');if(error)throw error;if(bytes>750000000)throw Error('录制已达到内存上限，请按镜头分段导出');
        api.seek(start+i/fps);const frame=new VideoFrame(composeFrame(),{timestamp:Math.round(i*1e6/fps),duration:Math.round(1e6/fps)});encoder.encode(frame,{keyFrame:i%(fps*2)===0});frame.close();
        if(i%8===0||encoder.encodeQueueSize>8){await encoder.flush();status('正在生成 '+(i+1)+' / '+count+' 帧。Esc 取消。');await new Promise(r=>setTimeout(r,0));}
      }
      await encoder.flush();if(error)throw error;const blob=PortalWebM.mux(chunks,width,height,fps);
      if(options.download!==false){const a=document.createElement('a'),url=URL.createObjectURL(blob);a.href=url;a.download='portal-film.webm';a.click();setTimeout(()=>URL.revokeObjectURL(url),60000);}
      status('视频已生成：'+count+' 帧，'+fps+' fps，'+width+' × '+height+'。');return blob;
    }finally{if(encoder&&encoder.state!=='closed')encoder.close();api.exporting=false;studioExportSize=null;resizePending=true;renderKey='';api.clean(previous.clean);api.seek(previous.time,true);}
  };
  api.example=()=>{const scene=minimal(getState());scene.objects=scene.objects.filter(o=>!['wallN','wallS','wallW','wallE','ceiling'].includes(o.id));
    const q=scene.camera.state.q,c=scene.camera.state.chart,S=scene.params.R,angles=sceneMath.angles([camera._restDirections()[0],camera._restDirections()[1],camera._restDirections()[2].map(x=>-x)]);
    const p1=q.map((x,i)=>x+(i===0?.6*S:0)),p2=q.map((x,i)=>x+(i===1?.2*S:0));
    return {version:'portal-studio-1',scene,timeline:{fps:60,width:1920,height:1080,shots:[
      {id:'first-person-and-geometry',kind:'physics',duration:12,camera:{mode:'static',chart:c,path:[{t:0,position:q,angles},{t:3,position:p1,angles},{t:7,position:p2,angles}]},diagram:{keys:[{t:0,expand:0},{t:3,expand:0},{t:4,expand:1,marker:[S,0,0],eye:[3,-6,3.2]},{t:7,expand:1,marker:[S+scene.params.a-scene.params.h,0,0],eye:[-3,-6,2]},{t:8,expand:0},{t:12,expand:0}],annotations:[{start:4,end:7,drawDuration:1,color:'#ff9145',width:4,space:'surface',coordinates:'uv',patch:'throat',points:[[.4,0],[.4,1]]},{start:4,end:7,drawDuration:1,color:'#7bf4d4',width:4,space:'surface',coordinates:'uv',patch:'b',points:[[.125,.55],[.625,.55]]}]}},
      {id:'rearrange',kind:'transition',duration:4,sceneKeys:[{t:0,params:scene.params,mouths:scene.mouths},{t:4,params:{...scene.params,h:scene.params.h*1.2},mouths:scene.mouths.map((m,i)=>({...m,center:m.center.map((x,j)=>x+(i===1&&j===0?S:0))}))}],camera:{mode:'static',chart:c,path:[{t:0,position:p2,angles},{t:4,position:q,angles}]}},
      {id:'physical-observer',kind:'physics',duration:4,camera:{mode:'physical',controls:[{t:0,acceleration:[0,0,0]},{t:1,acceleration:[.03,0,0]},{t:3,acceleration:[-.03,0,0]},{t:4,acceleration:[0,0,0]}]}}
    ]}};
  };
  const panel=$('studioPanel');panel.innerHTML=`<h2>07 / 场景、分镜与录制</h2><div class="buttonRow"><button id="loadState">载入 JSON</button><button id="saveState">保存 JSON</button></div><div id="studioDocumentType" class="hint" role="status"></div><div class="hint">支持场景或分镜文件，载入时自动识别。</div><button id="studioDemo" class="wide" style="margin-top:8px">载入示例分镜</button><div class="buttonRow"><button id="studioPlay">播放分镜</button><button id="studioExit">退出分镜</button></div><input id="studioSeek" type="range" min="0" max="1" step=".001" value="0" aria-label="分镜时间"><div id="studioClock" class="hint">0.00 / 0.00 s</div><div class="buttonRow"><button id="studioClean">干净画面 · H</button><button id="studioRecord">导出 WebM 视频</button></div><div class="row"><label><input id="studioFullSurface" type="checkbox"> 放大时补全另一半曲面</label></div><div class="buttonRow"><button id="studioPen">几何图画线</button><button id="studioUndo">撤销标注</button></div><input id="studioPenColor" type="color" value="#ff9145" aria-label="标注颜色"><div id="studioStatus" role="status">载入分镜 JSON 后可播放和录制；也可先载入示例。导出仅含主画面与几何图。Esc 返回编辑 / 取消录制。</div>`;
  const action=f=>()=>{try{const p=f();if(p?.catch)p.catch(e=>{status(e.message);api.clean(false);});}catch(e){status(e.message);}};
  $('loadState').onclick=()=>$('stateFile').click();
  $('saveState').onclick=action(()=>download(api.timeline?'portal-storyboard.json':'portal_scene.json',api.timeline?api.document():getState()));
  $('studioDemo').onclick=action(()=>api.load(api.example()));
  $('studioFullSurface').onchange=action(()=>{if(api.exporting)throw Error('录制期间不能修改曲面');const shot=compiled[currentIndex].shot;shot.diagram=shot.diagram||{};shot.diagram.fullSurface=$('studioFullSurface').checked;for(const k of shot.diagram.keys||[])delete k.unfold;api.seek(api.time);});
  $('studioPlay').onclick=action(()=>api.playing?api.pause():api.play());$('studioExit').onclick=action(api.clear);$('studioSeek').oninput=action(()=>{api.pause();api.seek(Number($('studioSeek').value));});
  $('studioClean').onclick=()=>api.clean(!document.body.classList.contains('filmClean'));$('studioRecord').onclick=action(()=>api.exportVideo());$('studioPen').onclick=action(()=>{if(!api.timeline)throw Error('请先载入分镜');api.annotate(!overlay.classList.contains('annotating'));});$('studioUndo').onclick=action(api.undoAnnotation);
  displayInfo();
  return api;
}
