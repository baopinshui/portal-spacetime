// The first ray segment is shared by the whole view. Rasterize conservative
// spacetime-prism bounds, do exact local intersections and peel four layers.
// Only pixels requiring a portal or more layers enter the large integrator.
let elasticRasterTarget=null,elasticRasterBusy=false;
function elasticSurfaceSource(){
 let s=$('elasticSurfaceShader').textContent;
 const start=s.indexOf(' if(solidDirect&&uSolidTileSize.w!=0){');if(start<0)throw Error('Elastic tile source anchor');
 let end=s.indexOf('{',start)+1,depth=1;while(depth){if(s[end]==='{')depth++;if(s[end]==='}')depth--;end++;}
 s=s.slice(0,start)+s.slice(end);
 const a=s.indexOf('void esQuery('),b=s.indexOf('void esSurface(',a);
 return s.slice(0,a)+$('elasticQueryShader').textContent+'\n'+s.slice(b);
}
function elasticRasterSource(vertex){
 const surface=$('elasticSurfaceShader').textContent.split('// Fetch attributes')[0];
 return '#version 300 es\nprecision highp float;precision highp int;\nconst float FAR=1.e20,HALFPI=1.5707963267948966;\nint nearestRow;uniform vec3 uParams,uCamQ;uniform vec2 uResolution;uniform float uInvC,uTanHalfFov,uRayMix;\n'+surface+'\n'+$(vertex?'elasticRasterVertex':'elasticRasterFragment').textContent;
}
function elasticDirectSource(){
 let s=elasticShader(elasticOrbit(unitsShader($('fragmentShader').textContent)));
 s=s.replace('#version 300 es','#version 300 es\n#define ES_EXTERNAL_ONLY');
 const a=s.indexOf('void esQuery('),b=s.indexOf('void esSurface(',a);
 // A discard inside scene4's callee triggers an FXC missing-return failure
 // after ANGLE's discard rewriting. Carry the decision back to main explicitly.
 s=s.slice(0,a)+`bool solidCacheMiss=false;void esQuery(int chart,vec3 ro,vec3 rd,float t,float dt,inout float best){vec4 X=vec4(ro,(uSolidTime.z+t*uInvC)/uSolidTime.y),K=vec4(rd,dt*uInvC/uSolidTime.y);solidCacheMiss=!esCached(X,K,best);}\n`+s.slice(b);
 const main=s.lastIndexOf('void main(){'),init=s.slice(main,s.indexOf('  float axisK=',main));
 return s.slice(0,main)+init+`
 vec3 col=vec3(0.);bool done=false;float traveled=0.,distance=0.;
 solidDirect=true;rayPair=0;vec4 K=vec4(rayDT,v);
 for(int layer=0;layer<uSolidWork.w;layer++){
  distance=scene4(0,q,v,rayTime,rayDT);
  if(solidCacheMiss)break;
  mouthUnresolvedDistance=FAR;float mouth=FAR;
  for(int m=0;m<uMouthCount;m++)mouth=min(mouth,pmHit(q,v,rayTime,rayDT,m,min(distance,mouth)));
  if(mouth<distance||mouthUnresolvedDistance<=min(distance,mouth)&&mouthUnresolvedDistance<FAR*.5)break;
  if(solidNearest&&solidOpacity<.9999){
   vec3 color;float energy;esShade(K,rayScale,color,energy);
   if(uRadiometry>0.&&!esDataColor()){vec3 original=color;float D=1./max(energy,1.e-8);if(uColorShift)color=shiftRGB(color,D);if(uDoppler)color*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);color=mix(original,color,uRadiometry);}
   solidAccum+=solidTransmission*solidOpacity*color;solidTransmission*=1.-solidOpacity;
   float advance=distance+3.e-5;q+=v*advance;rayTime+=rayDT*advance;traveled+=advance;continue;
  }
  if(nearestRow>=0)shadeObjectHit(K,rayScale,traveled,distance,col,sourceEnergy);
  else{col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}done=true;break;
 }
 if(!done)discard;
 if(uRadiometry>0.&&!esDataColor()){vec3 original=col;float D=1./max(sourceEnergy,1.e-8);if(uColorShift)col=shiftRGB(col,D);if(uDoppler)col*=clamp(D*D*D,uBrightnessRange.x,uBrightnessRange.y);col=mix(original,col,uRadiometry);}
 col=solidAccum+solidTransmission*col;
 col=vec3(1.)-exp(-max(col,vec3(0.))*uExposure);
 outColor=vec4(pow(clamp(col,0.,1.),vec3(1./2.2)),1.);
}`;
}
function elasticRasterEligible(){return !!elasticState.dataset?.timeTree&&!properMapPass&&camera.state.chart===0&&Math.hypot(...camera.U.slice(1))<1e-12&&settings.debug===0;}
function elasticRasterCandidates(view){
 const {sqrt,max,min,round,floor,abs}=Math;
 const d=elasticState.dataset,size=view?.size||[canvas.width,canvas.height],w=size[0],h=size[1],q=camera.state.q,B=camera._restDirections(),tan=Math.tan(settings.fov*Math.PI/360),blend=PortalStudioCore.rayVisual(settings.rayMix??settings.rayMode).blend;
 const time=unitsEpoch/lightC(),windowStart=floor(time*10)/10,pose=[w,h,settings.fov,blend,...q,...B.flat(),d.cutRender?.axis,d.cutRender?.cut,d.timeNodes,d.currentTriangles].join(':'),key=time+':'+pose,selectionKey=windowStart+':'+pose;
 if(d.rasterCandidates?.selectionKey===selectionKey){d.rasterCandidates.key=key;return d.rasterCandidates;}
 const start=performance.now(),tree=d.timeTree,n=d.timeNodes,ratio=(1-blend)/lightC(),c=lightC(),speed=elasticGeometry(d.meta).speed,gamma=1/sqrt(1-(speed/c)**2),L=Math.PI*params.h/2;
 const tx=tan*(1+4/w),ty=tan*(h+4)/w,planes=[B[2],...[-1,1].flatMap(sign=>[B[2].map((v,j)=>tx*v+sign*B[0][j]),B[2].map((v,j)=>ty*v+sign*B[1][j])])];
 let records=d.rasterRecordBuffer||new Int32Array(4096),used=0,far=1,visits=0;
 for(let ch=0;ch<2;ch++)for(let node=0;node<n;){
  visits++;const at=(ch*n+node)*12,skip=round(tree[at+10]);
  if(tree[at]>tree[at+4]){node=skip;continue;}
  let near2=0,far2=0;
  for(let j=0;j<3;j++){near2+=max(tree[at+j]-q[j],0,q[j]-tree[at+4+j])**2;far2+=max(abs(tree[at+j]-q[j]),abs(tree[at+4+j]-q[j]))**2;}
  if(windowStart+.1-ratio*sqrt(near2)<tree[at+3]-2e-5||windowStart-ratio*sqrt(far2)>tree[at+7]+2e-5){node=skip;continue;}
  let outside=false;for(const p of planes){const support=p[0]*(tree[at+(p[0]>0?4:0)]-q[0])+p[1]*(tree[at+1+(p[1]>0?4:0)]-q[1])+p[2]*(tree[at+2+(p[2]>0?4:0)]-q[2]);if(support<0){outside=true;break;}}
  if(outside){node=skip;continue;}
  if(tree[at+8]>=0&&tree[at+9]>=0){node++;continue;}
  const first=round(-(tree[at+8]<0?tree[at+8]:tree[at+9])-1),frame=round(tree[at+11]);
  let tmin=windowStart-ratio*sqrt(far2),tmax=windowStart+.1-ratio*sqrt(near2);
  if(ch===1){const k=(2*n+node)*12,factor=speed/(c*c);tmin=tmin/gamma-factor*(params.a+tree[k+6]-L);tmax=tmax/gamma-factor*(params.a+tree[k+2]-L);}
  const fa=max(frame,floor((tmin-d.meta.start)/d.meta.dt-2e-4)),fb=min(frame+d.meta.fineBlockFrames,d.meta.frames-1,floor((tmax-d.meta.start)/d.meta.dt+2e-4)+1);
  const required=used+4;if(required>records.length){const next=new Int32Array(2*records.length);next.set(records);records=next;}
  if(fb>fa){records[used++]=first;records[used++]=fa;records[used++]=fb;records[used++]=ch;}
  far=max(far,sqrt(far2)+1);node=skip;
 }
 d.rasterRecordBuffer=records;const result={key,selectionKey,instances:records.subarray(0,used),count:used/4*192,patches:used/4,far,visits,cpuMS:performance.now()-start};
 d.rasterCandidates=result;return result;
}
function elasticRasterDispose(){const r=elasticRasterTarget;if(!r)return;for(const t of [r.hits,r.instances,...r.colors])gl.deleteTexture(t);for(const f of r.fbos)gl.deleteFramebuffer(f);gl.deleteRenderbuffer(r.depth);elasticRasterTarget=null;}
function elasticRasterResize(w,h){
 if(elasticRasterTarget?.w===w&&elasticRasterTarget?.h===h)return elasticRasterTarget;
 elasticRasterDispose();const r={w,h,colors:[],fbos:[],layers:4,key:null};
 r.hits=gl.createTexture();gl.activeTexture(gl.TEXTURE0+14);gl.bindTexture(gl.TEXTURE_2D_ARRAY,r.hits);gl.texStorage3D(gl.TEXTURE_2D_ARRAY,1,gl.RGBA32F,w,h,4);for(const p of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D_ARRAY,p,gl.NEAREST);
 r.depth=gl.createRenderbuffer();gl.bindRenderbuffer(gl.RENDERBUFFER,r.depth);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w,h);
 for(let j=0;j<2;j++){
  const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,w,h);for(const p of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,p,gl.NEAREST);
  const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,r.depth);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('弹性体可见表面缓存无法分配');r.colors.push(t);r.fbos.push(f);
 }
 elasticRasterTarget=r;return r;
}
function elasticRasterBind(){
 const r=elasticRasterTarget,d=elasticState.dataset,enabled=!!r&&!elasticRasterBusy&&!properMapPass&&elasticRasterEligible()&&r.dataset===d&&r.key===d.rasterCandidates?.key;
 uniform('uSolidHits','uniform1i',14);uniform('uSolidHitLayers','uniform1i',enabled?r.layers:0);
 if(enabled){gl.activeTexture(gl.TEXTURE0+14);gl.bindTexture(gl.TEXTURE_2D_ARRAY,r.hits);gl.activeTexture(gl.TEXTURE0);}
}
// Keep individual D3D dispatches bounded without changing samples or geometry.
function elasticRasterInstances(count){
 for(let start=0;start<count;start+=3072){
  uniform('uSolidInstanceBase','uniform1i',start);
  gl.drawArraysInstanced(gl.TRIANGLES,0,6,Math.min(3072,count-start));
 }
}
function elasticDrawTiles(view){
 const size=view?.size||[canvas.width,canvas.height],origin=view?.origin||[0,0],enabled=gl.isEnabled(gl.SCISSOR_TEST),box=gl.getParameter(gl.SCISSOR_BOX);
 gl.enable(gl.SCISSOR_TEST);
 try{
  for(let y=0;y<size[1];y+=64)for(let x=0;x<size[0];x+=128){
   const left=Math.max(origin[0]+x,enabled?box[0]:-Infinity),bottom=Math.max(origin[1]+y,enabled?box[1]:-Infinity),right=Math.min(origin[0]+Math.min(x+128,size[0]),enabled?box[0]+box[2]:Infinity),top=Math.min(origin[1]+Math.min(y+64,size[1]),enabled?box[1]+box[3]:Infinity);
   if(right>left&&top>bottom){gl.scissor(left,bottom,right-left,top-bottom);gl.drawArrays(gl.TRIANGLES,0,3);}
  }
 }finally{gl.scissor(...box);if(!enabled)gl.disable(gl.SCISSOR_TEST);}
}
function elasticRasterWarmup(entry){
 const r=elasticRasterResize(canvas.width,canvas.height),candidate=elasticRasterCandidates(null),depth=gl.isEnabled(gl.DEPTH_TEST),mask=gl.getParameter(gl.DEPTH_WRITEMASK),func=gl.getParameter(gl.DEPTH_FUNC);
 try{
  gl.activeTexture(gl.TEXTURE0+15);if(r.instances)gl.deleteTexture(r.instances);r.instances=solidTexture(candidate.instances,4,true);r.selectionKey=candidate.selectionKey;
  gl.bindFramebuffer(gl.FRAMEBUFFER,r.fbos[0]);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);gl.depthFunc(gl.LESS);
  gl.clearBufferfv(gl.COLOR,0,new Float32Array([1e20,0,0,0]));gl.clearBufferfv(gl.DEPTH,0,new Float32Array([1]));elasticRasterBusy=true;
  drawPass(entry.program,entry.locations,null,()=>{
   gl.activeTexture(gl.TEXTURE0+15);gl.bindTexture(gl.TEXTURE_2D,r.instances);uniform('uSolidInstances','uniform1i',15);
   gl.activeTexture(gl.TEXTURE0+14);gl.bindTexture(gl.TEXTURE_2D,r.colors[1]);uniform('uSolidPrevious','uniform1i',14);
   uniform('uSolidPeel','uniform1i',0);uniform('uSolidDepthFar','uniform1f',candidate.far);uniform('uSolidInstanceBase','uniform1i',0);
   gl.drawArraysInstanced(gl.TRIANGLES,0,6,1);
  });
 }finally{elasticRasterBusy=false;gl.depthMask(mask);gl.depthFunc(func);if(!depth)gl.disable(gl.DEPTH_TEST);}
}
function elasticDrawRaster(view){
 if(!elasticRasterEligible()||!properPrograms.elasticRasterUnits?.program||!properPrograms.elasticDirectUnits?.program)return false;
 const size=view?.size||[canvas.width,canvas.height],savedFB=gl.getParameter(gl.FRAMEBUFFER_BINDING),viewport=gl.getParameter(gl.VIEWPORT),scissor=gl.isEnabled(gl.SCISSOR_TEST),depth=gl.isEnabled(gl.DEPTH_TEST),depthMask=gl.getParameter(gl.DEPTH_WRITEMASK),depthFunc=gl.getParameter(gl.DEPTH_FUNC),blend=gl.isEnabled(gl.BLEND),cull=gl.isEnabled(gl.CULL_FACE);
 const r=elasticRasterResize(...size),candidates=elasticRasterCandidates(view);
 try{
  gl.disable(gl.SCISSOR_TEST);gl.disable(gl.STENCIL_TEST);gl.disable(gl.BLEND);gl.disable(gl.CULL_FACE);
  if(r.key!==candidates.key||r.dataset!==elasticState.dataset){
   if(r.selectionKey!==candidates.selectionKey||r.dataset!==elasticState.dataset){if(r.instances)gl.deleteTexture(r.instances);gl.activeTexture(gl.TEXTURE0+15);r.instances=solidTexture(candidates.instances,4,true);r.selectionKey=candidates.selectionKey;}
   gl.viewport(0,0,...size);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);gl.depthFunc(gl.LESS);elasticRasterBusy=true;
   const pass=properPrograms.elasticRasterUnits;
   for(let layer=0;layer<r.layers;layer++){
    gl.bindFramebuffer(gl.FRAMEBUFFER,r.fbos[layer%2]);gl.clearBufferfv(gl.COLOR,0,new Float32Array([1e20,0,0,0]));gl.clearBufferfv(gl.DEPTH,0,new Float32Array([1]));
    drawPass(pass.program,pass.locations,{size,origin:[0,0]},()=>{
     gl.activeTexture(gl.TEXTURE0+15);gl.bindTexture(gl.TEXTURE_2D,r.instances);uniform('uSolidInstances','uniform1i',15);
     gl.activeTexture(gl.TEXTURE0+14);gl.bindTexture(gl.TEXTURE_2D,r.colors[(layer+1)%2]);uniform('uSolidPrevious','uniform1i',14);
     uniform('uSolidPeel','uniform1i',layer);uniform('uSolidDepthFar','uniform1f',candidates.far);
     elasticRasterInstances(candidates.count);
    });
    gl.activeTexture(gl.TEXTURE0+14);gl.bindTexture(gl.TEXTURE_2D_ARRAY,r.hits);gl.copyTexSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,layer,0,0,...size);
   }
   r.key=candidates.key;r.dataset=elasticState.dataset;
  }
  elasticRasterBusy=false;gl.disable(gl.DEPTH_TEST);
  const mapped=!view&&settings.transferEnabled!==false&&properPrograms.mapFinite&&properPrograms.resolve;
  if(mapped){const scale=Math.max(.0625,Math.min(.5,settings.transferScale??.125)),width=Math.max(4,Math.ceil(size[0]*scale)),height=Math.max(4,Math.ceil(size[1]*scale));properMapResize(width,height);properMapAspect=size[1]/size[0];properMapPass=1;for(let layer=0;layer<properMapTarget.layers;layer++)properMapCompute(properPrograms.mapFinite,layer);properMapPass=0;}
  gl.bindFramebuffer(gl.FRAMEBUFFER,savedFB);gl.viewport(...viewport);if(scissor)gl.enable(gl.SCISSOR_TEST);
  gl.enable(gl.STENCIL_TEST);gl.stencilMask(255);gl.clearStencil(0);gl.clear(gl.STENCIL_BUFFER_BIT);gl.stencilFunc(gl.ALWAYS,1,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.REPLACE);
  const pass=properPrograms.elasticDirectUnits;drawPass(pass.program,pass.locations,view,()=>elasticDrawTiles(view));
  if(mapped){gl.stencilFunc(gl.EQUAL,0,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.INCR);drawPass(properPrograms.resolve.program,properPrograms.resolve.locations,view,()=>elasticDrawTiles(view));}
  gl.stencilMask(0);gl.stencilFunc(gl.EQUAL,0,255);gl.stencilOp(gl.KEEP,gl.KEEP,gl.KEEP);drawPass(properProgram,properLocations,view,()=>elasticDrawTiles(view));
  diagnostics.elasticRaster={instances:candidates.count,instanceBatch:3072,pixelBatch:[128,64],treeVisits:candidates.visits,candidateMS:candidates.cpuMS,layers:r.layers,resolution:size};
  return true;
 }finally{
  elasticRasterBusy=false;properMapPass=0;gl.bindFramebuffer(gl.FRAMEBUFFER,savedFB);gl.viewport(...viewport);gl.disable(gl.STENCIL_TEST);gl.stencilMask(255);
  gl.depthMask(depthMask);gl.depthFunc(depthFunc);if(scissor)gl.enable(gl.SCISSOR_TEST);else gl.disable(gl.SCISSOR_TEST);if(depth)gl.enable(gl.DEPTH_TEST);else gl.disable(gl.DEPTH_TEST);if(blend)gl.enable(gl.BLEND);if(cull)gl.enable(gl.CULL_FACE);gl.activeTexture(gl.TEXTURE0);
 }
}
