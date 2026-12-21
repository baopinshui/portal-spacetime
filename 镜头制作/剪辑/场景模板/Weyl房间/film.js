// Camera coordinates in metres. The unit basis of the native desk remains
// fixed in template space, so lights, contact and grain travel with it.
const studioAngle=Math.atan2(-1.13,.08);
const setDesk={bearing:247.5,radius:5.86,unit:.17,yaw:0};
function deskTransform(options={}){
 const D={...setDesk,...options};
 const phi=D.bearing*Math.PI/180,angle=phi-Math.PI/2+D.yaw*Math.PI/180;
 const anchor=rot([D.radius,0,8.84*D.unit],phi);
 const angleToAsset=studioAngle-angle,co=Math.cos(angleToAsset),si=Math.sin(angleToAsset);
 return {anchor,angle,axes:[co,si,0,-si,co,0,0,0,1],unit:D.unit,
   world:p=>add(anchor,rot(p,angle),D.unit),
   local:p=>mul(rot(add(p,anchor,-1),-angle),1/D.unit)};
}
const placed=deskTransform();
function liveView(){
 return {eye:sim[0],basis:cameraAxes().flat(),p:sim[1],time:sim[5][1],scale:scaleOf(sim),watch,c,
   spacelike,shift:frequencyScale(),pillar:pillarVisible,desk:$('desk').checked,
   labels:$('labels').checked,clocks:$('clocks').checked,quality:+$('quality').value,
   hfov:+$('fov').value,transform:placed,chair:seat,tool};
}
function drawView(w,h,o){
 if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
 gl.viewport(0,0,w,h);gl.uniform2f(loc.size,w,h);
 gl.uniform3fv(loc.eye,o.eye);gl.uniformMatrix3fv(loc.basis,false,o.basis);
 gl.uniform3fv(loc.momentum,o.p);gl.uniform1f(loc.roomTime,o.time%60);
 gl.uniform1f(loc.invC,1/o.c);gl.uniform1i(loc.spacelike,o.spacelike);
 gl.uniform1f(loc.freqScale,o.shift===1&&dot(o.p,o.p)===0?0:o.shift);
 gl.uniform1i(loc.clocks,o.clocks);
 gl.uniform1f(loc.focal,Math.tan(o.hfov*Math.PI/360)*h/w);
 gl.uniform1f(loc.quality,o.quality);gl.uniform1i(loc.labels,o.labels);
 gl.uniform1i(loc.pillar,o.pillar);gl.uniform1i(loc.deskOn,o.desk);
 const a=o.chair,visible=!!a&&(o.desk||a.phase!=='home');
 gl.uniform1i(loc.seatOn,visible);
 if(visible){
   const x=Math.cos(a.yaw),y=Math.sin(a.yaw),u=a.scale*o.transform.unit;
   gl.uniformMatrix3fv(loc.seatAxes,false,[x,-y,0,y,x,0,0,0,1]);
   gl.uniform3fv(loc.seatOrigin,a.pos);
   gl.uniform1f(loc.seatUnit,u);
   gl.uniform1f(loc.seatGap,Math.max(0,a.pos[2]/u-chairShape.half));
 }
 if(o.desk||visible){
   gl.uniform3fv(loc.deskAnchor,o.transform.anchor);
   gl.uniformMatrix3fv(loc.deskAxes,false,o.transform.axes);
   gl.uniform1f(loc.deskUnit,o.transform.unit);
 }
 const equipped=o.tool?.lift>0;
 gl.uniform1f(loc.observerScale,o.scale);
 if(equipped){gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.ALWAYS);}
 gl.drawArrays(gl.TRIANGLES,0,3);
 if(equipped){gl.depthFunc(gl.LEQUAL);drawPicker(w,h,o);gl.disable(gl.DEPTH_TEST);}
 return canvas;
}
function cameraBasis(eye,target,up){
 const forward=unit(add(target,eye,-1));
 const side=cross(forward,up);
 if(!(Math.hypot(...side)>0))throw Error('请指定不同的机位和目标，以及与视线不平行的 up');
 const right=unit(side);
 return [...right,...cross(right,forward),...forward];
}
function filmView(k,w,h,params){
 const desk=params.desk!==false,T=params.deskPose?deskTransform(params.deskPose):placed;
 const eye=params.eye??rot([deskView.r,0,deskView.z],deskBearing);
 const target=params.target??add(eye,rot([1,0,Math.tan(deskView.pitch)],deskBearing));
 const basis=params.basis??cameraBasis(eye,target,params.up??[0,0,1]);
 const p=params.p??[0,0,0],scale=params.scale??1,c=params.c??1;
 const spacelike=params.spacelike??false,time=params.time??k/60;
 const hfov=params.hfov??(params.fov==null?deskView.hfov:360/Math.PI*Math.atan(Math.tan(params.fov*Math.PI/360)*w/h));
 const quality=params.quality??.55;
 if(!(eye[2]>=0&&eye[2]<=H&&rr(eye)<R*R&&(! (params.pillar??true)||rr(eye)>=1)))throw RangeError('相机位于房间外或柱体内');
 if(!(c>0&&scale>0&&quality>0&&hfov>0&&hfov<180&&T.unit>0&&basis.length===9&&p.length===3)||
   ![...eye,...basis,...p,...T.anchor,...T.axes,c,scale,quality,time,hfov].every(Number.isFinite))throw RangeError('无效的摄像机或场景参数');
 const shift=spacelike||params.shift===false?0:(params.clockShift===false?1:scale);
 return {eye,basis,p,scale,time,c,quality,shift,hfov,spacelike,desk,transform:T,labels:params.labels??true,
   chair:params.chair===false?null:(params.chair??seated(T)),tool:params.tool,clocks:params.clocks??true,pillar:params.pillar??true};
}
const resolvedFrame=document.createElement('canvas');
function filmFrame(k=0,w=1920,params={}){
 const h=params.height??Math.round(9*w/16);
 if(!(Number.isInteger(w)&&Number.isInteger(h)&&w>0&&h>0&&w<=8192&&h<=8192))throw RangeError('输出尺寸无效');
 const ss=params.ss??(w<=4096&&h<=4096?2:1);
 if(![1,2,3,4].includes(ss)||ss*Math.max(w,h)>8192)throw RangeError('超采样后的单边分辨率不得超过 8192');
 const view=filmView(k,w,h,params);
 drawView(w*ss,h*ss,view);
 if(canvas.width!==gl.drawingBufferWidth||canvas.height!==gl.drawingBufferHeight||gl.isContextLost())throw Error('当前 GPU 无法创建指定的渲染缓冲区');
 if(ss!==1){
   if(resolvedFrame.width!==w||resolvedFrame.height!==h){resolvedFrame.width=w;resolvedFrame.height=h;}
   const ctx=resolvedFrame.getContext('2d',{alpha:false});
   ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
   ctx.drawImage(canvas,0,0,w,h);
 }
 return {canvas:ss===1?canvas:resolvedFrame,width:w,height:h,eye:view.eye,basis:view.basis,hfov:view.hfov,
         scale:view.scale,time:view.time,chair:view.chair,tool:view.tool,p:view.p,spacelike:view.spacelike};
}
function renderFrame(k=0,w=1920,params={}){
 const {canvas:surface,...meta}=filmFrame(k,w,params);
 const image=surface.toDataURL(params.format==='jpeg'?'image/jpeg':'image/png',.986).split(',')[1];
 return {...meta,image};
}
function publishAPI(mesh,offline){
 function state(){
   const v=liveView();
   return {eye:v.eye.slice(),basis:v.basis,p:v.p.slice(),scale:v.scale,time:v.time,watch,c,
     shift:$('shift').checked,clockShift:$('clockShift').checked,spacelike:v.spacelike,
     chair:{...seat,pos:seat.pos.slice(),v:seat.v.slice()},tool:{...tool},pillar:v.pillar,desk:v.desk,labels:v.labels,clocks:v.clocks,quality:v.quality,hfov:v.hfov};
 }
 function circle(sign){
   if(!offline||![1,-1].includes(sign))throw Error('离线环绕方向应为 +1 或 -1');
   orbitStart(sign);
   return state();
 }
 function begin(index=0,mode={}){
   if(!offline)throw Error('逐帧推进请用 ?render=1');
   if(!Number.isInteger(index)||index<0||index>5)throw RangeError('机位编号越界');
   clearInput();shot(index);
   if(mode.free)setMode(true);
   speed=mode.speed??3.6;thrust=mode.thrust??4;c=mode.c??1;
   if(!(speed>0&&thrust>0&&c>0))throw RangeError('速度、推力、光速须为正数');
   setPillar(mode.pillar??true);
   $('desk').checked=mode.desk??true;
   $('shift').checked=mode.shift??true;
   $('clockShift').checked=mode.clockShift??true;
   $('clocks').checked=mode.clocks??true;
   $('labels').checked=mode.labels??true;
   setRay(!!mode.spacelike);
   if(mode.orbit)orbitStart(Math.sign(mode.orbit));
   return state();
 }
 function step(seconds=1/60,control=[0,0,0],turnDegrees){
   if(!offline)throw Error('逐帧推进请用 ?render=1');
   if(!(Number.isFinite(seconds)&&seconds>=0&&control.length===3&&control.every(Number.isFinite)))throw RangeError('推进参数错误');
   if(turnDegrees&&!(turnDegrees.length===3&&turnDegrees.every(Number.isFinite)))throw RangeError('转头参数错误');
   ride(seconds,control,turnDegrees&&dot(turnDegrees,turnDegrees)?turnDegrees:null);
   return state();
 }
 function action(a){seatAction(a);return state();}
 window.WeylRoom=Object.freeze({action,frame:filmFrame,renderFrame,deskTransform,state,begin,step,circle,mesh,offline,
   room:Object.freeze({radius:R,height:H,pillar:1,referenceAzimuth:247.5})});
}