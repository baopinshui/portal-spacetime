const fs=require('fs'),path=require('path'),dir=__dirname,root=path.dirname(dir),read=n=>fs.readFileSync(path.join(dir,n),'utf8');
let h=read('original-v3-before-proper.html').replace(/\r\n/g,'\n');
function replace(a,b){if(!h.includes(a))throw Error('Missing build anchor: '+a.slice(0,90));h=h.replace(a,()=>b);}
replace('function fogDistance(value=170)', 'function fogDistance(value=0)');
replace('fogDistance:170,debug:', 'fogDistance:PortalStudioCore.fogDistance(),debug:');
replace('for="fogDistance">170 × R</output>', 'for="fogDistance">关闭</output>');
replace('value="170" aria-describedby="fogDistanceHint"', 'value="0" aria-describedby="fogDistanceHint"');
replace('越大越清晰；0 关闭雾化。默认 170 × R。', '默认关闭。调到正值可开启远景雾，数值越大雾越淡。');
replace('vec3 shadeLit(',read('../studio/display-curve.glsl')+'\nvec3 shadeLit(');
replace('uniform float uRayMix,uRadiometry;',`uniform float uRayMix,uRadiometry;
// Backward photons have unit frequency at the observer.
float frequencyLimitColor(float frequency){
  const float limit=64.;
  if(uRayMix==0.&&frequency>0.&&!isinf(frequency)){
    if(frequency>=limit)return 0.;
    if(frequency<=1./limit)return 1.;
  }
  return -1.;
}`);
replace('outColor=vec4(pow(clamp(col,0.,1.),vec3(1./2.2)),1.);',
  'if(uDebug==0&&done&&!singular&&!unresolvedMouth&&!failed){float endpoint=frequencyLimitColor(sourceEnergy);if(endpoint>=0.){outColor=vec4(vec3(endpoint),1.);return;}}\n  vec3 displayRGB=pow(clamp(col,0.,1.),vec3(1./2.2));\n  outColor=vec4(uDebug==0&&done&&!singular&&!unresolvedMouth&&!failed?displayCurve(displayRGB):displayRGB,1.);');
const rimEntry=read('rim-entry.glsl');
// The singular-chart program keeps the original double-single quartic and
// its residual tolerance, and shares the local-coordinate root verification.
const originalShader=h.match(/<script id="fragmentShader"[^>]*>([\s\S]*?)<\/script>/)[1]
 .replace('float mouthHit(vec3 worldP',()=>rimEntry+'\nfloat mouthHit(vec3 worldP')
 .replace('float shift=-dot(pLo,d),origin=lo+shift;', 'float shift=-dot(pLo,d);')
 .replace('float best=FAR,span=max(hi-lo,ep);','float span=max(hi-lo,ep);')
 .replace(/  for\(int j=0;j<6;j\+\+\)\{\s+float x=j<4\?roots[\s\S]*?if\(best<\.5\*FAR\)return best\/speed;/,
  '  float offset=rimEntryOffset(roots,seed,S,shift,seedOrigin,pLo,d,hi-lo,ep,12.);\n  if(offset<.5*FAR)return max(lo+offset,0.)/speed;');
if(!originalShader.includes('ep,12.);')||originalShader.includes('pLo+(t-lo)*d'))throw Error('Inertial rim entry build anchor');
// Remove scene-level twist at every CPU,
// scene-document and uniform input. Only mouth orientation carries roll.
replace(h.match(/<script id="studio-gluing">[\s\S]*?<\/script>/)[0],'<script id="studio-gluing">\n'+read('gluing.js')+'\n</script>');
replace('for(let i=0;i<this.mouths.length;i+=2)this.mouths[i]=','for(let i=0;i<this.mouths.length;i++)if(i%2===0||this.mouths[i].gluing!==undefined)this.mouths[i]=');
replace('mouthConfigs=JSON.parse(JSON.stringify(data.mouths));','mouthConfigs=PortalGluing.normalizeScene({mouths:JSON.parse(JSON.stringify(data.mouths))}).mouths;');
replace('const document=clone(input),timeline=document.timeline||document;','const document=clone(input),timeline=document.timeline||document;\n  if(document.scene)document.scene=root.PortalGluing.normalizeScene(document.scene);');
replace('shot.id=shot.id||', 'if(shot.scene)shot.scene=root.PortalGluing.normalizeScene(shot.scene);if(shot.sceneKeys)shot.sceneKeys=shot.sceneKeys.map(root.PortalGluing.normalizeScene);\n    shot.id=shot.id||');
replace('scene:clone(document.scene||base),timeline,duration','scene:root.PortalGluing.normalizeScene(clone(document.scene||base)),timeline,duration');
replace('twist:PortalGluing.normalize(next[m-m%2].gluing).twist','twist:0');
replace('twist:C.mix(glue0.twist,glue1.twist,u)','twist:0');
replace("布景过渡中可以连续改变转角。","布景过渡中可以连续改变门的朝向。");
replace('(g.twist%360)*Math.PI/180', '0');
replace('void externalToThroat4(',read('motion.glsl')+'\n'+read('hit-cache.glsl')+'\nvoid externalToThroat4(');
replace('mouthLocalEvent(m,vec4(rayTime,q)),true),K=glueFour(m,mouthLocalFour(m,vec4(rayDT,v)),true)','pmLocal(m,vec4(rayTime,q)),true),K=glueFour(m,pmLocalFour(m,vec4(rayDT,v),X.x),true)');
replace('vec4 X=mouthWorldEvent(m,glueFour(m,vec4(rayTime,x),false)),K=mouthWorldFour(m,glueFour(m,vec4(rayDT,w),false));','vec4 X=pmWorld(m,glueFour(m,vec4(rayTime,x),false)),K=pmWorldFour(m,glueFour(m,vec4(rayDT,w),false),rayTime);');
replace('vec4 X=glueFour(m,pmLocal(m,vec4(rayTime,q)),true),K=glueFour(m,pmLocalFour(m,vec4(rayDT,v),X.x),true);','PM portalFrame;vec4 local,tangent;pmHitData(m,vec4(rayTime,q),vec4(rayDT,v),portalFrame,local,tangent);vec4 X=glueFour(m,local,true),K=glueFour(m,tangent,true);');
replace('vec4 X=pmWorld(m,glueFour(m,vec4(rayTime,x),false)),K=pmWorldFour(m,glueFour(m,vec4(rayDT,w),false),rayTime);','PM portalFrame=pmAt(m,rayTime);vec4 X=portalFrame.z+portalFrame.F*glueFour(m,vec4(0.,x),false),K=portalFrame.F*glueFour(m,vec4(rayDT,w),false);');
replace('float mouthHit(vec3 worldP,vec3 worldV,float rayTime,float rayDT,int m,float cutoff){\n  vec4 event=mouthLocalEvent(m,vec4(rayTime,worldP));\n  vec4 tangent=mouthLocalFour(m,vec4(rayDT,worldV));\n  vec3 p=event.yzw,v=tangent.yzw;','float mouthHitLocal(vec3 p,vec3 v,float cutoff){');
{const start=h.indexOf('float mouthHitLocal('),open=h.indexOf('{',start);let end=open+1,depth=1;while(depth&&end<h.length){if(h[end]==='{')depth++;if(h[end]==='}')depth--;end++;}if(depth)throw Error('mouth intersection boundary');h=h.slice(0,start)+rimEntry+'\n'+read('static-hit.glsl')+h.slice(end);}
replace('// Exact developed charts at a simple zero of b(s).','float mouthHit(vec3 worldP,vec3 worldV,float rayTime,float rayDT,int m,float cutoff){return mouthHitLocal(mouthLocalEvent(m,vec4(rayTime,worldP)).yzw,mouthLocalFour(m,vec4(rayDT,worldV)).yzw,cutoff);}\n'+read('thin-hit.glsl')+'\n'+read('steady-hit.glsl')+'\n'+read('hit.glsl')+'\n'+read('metric.glsl')+'\n// Exact developed charts at a simple zero of b(s).');
replace('float tm=mouthHit(q,v,rayTime,rayDT,m,min(ts,tp))','float tm=pmHit(q,v,rayTime,rayDT,m,min(ts,tp))');
replace('  // Mutually exclusive visible statuses: unresolved singular / NaN / budget / complete.','  if(uDebug==6){outColor=vec4(rayTime,q);return;}\n  if(uDebug==7){outColor=vec4(rayDT,v)*rayScale;return;}\n  // Mutually exclusive visible statuses: unresolved singular / NaN / budget / complete.');
replace('int nearestRow;','int nearestRow;bool nearestAttached=false;vec4 nearestAttachedU;float nearestAttachedGlyph=0.;');
replace('nearestRow=row;nearestReading=reading+objectReadingOffset;','nearestAttached=false;nearestRow=row;nearestReading=reading+objectReadingOffset;');
replace('sourceEnergy=emitterFrequency(K,obj(row,1),rayScale);','sourceEnergy=emitterFrequency(K,nearestAttached?nearestAttachedU:obj(row,1),rayScale);');
replace('if(shape==5&&abs(pos.z)>obj(row,5).z*.2401)base=pos.z>0.?vec3(1.,.52,.035):vec3(.025,.46,1.);','if(shape==5){float glyph=nearestAttached?nearestAttachedGlyph:(abs(pos.z)>obj(row,5).z*.2401?sign(pos.z):0.);if(glyph!=0.)base=glyph>0.?vec3(1.,.52,.035):vec3(.025,.46,1.);}');
replace('float scene4(int chart,vec3 ro,vec3 rd,float rayTime,float rayDT){',read('markers.glsl')+'\nfloat scene4(int chart,vec3 ro,vec3 rd,float rayTime,float rayDT){');
// Finish the linked-list state before the moving-marker query. Ordinary
// material rows must not stay live across its trajectory/frame evaluation.
replace('    vec4 repeatData=obj(row,13),O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6);','    vec4 repeatData=obj(row,13);\n    if(repeatData.x<0.){nextRow=following;copy=-1;pmMarkerHit(row,X,K,best);continue;}\n    vec4 O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6);');
replace('if((chart==1||chart==2)&&iter+1<uBudget&&abs(v.z)>1.e-12)','if(uProperPairs[rayPair]==0&&(chart==1||chart==2)&&iter+1<uBudget&&abs(v.z)>1.e-12)');
replace('    }else if(chart==1||chart==2){\n      float ts=',read('step.glsl')+'    }else if(chart==1||chart==2){\n      float ts=');
// A dynamic scene is restricted to the regular, non-self-intersecting atlas.
// Drop the singular-chart kernels from this program before driver compilation.
// The independent inertial program retains every original chart and shortcut.
const dynamicTail=h.indexOf('    }else if(chart==1||chart==2){\n      float ts=',h.indexOf('}else if(uProperPairs[rayPair]!=0)'));
const dynamicEnd=h.indexOf('\n  }\n  if(uDebug==6)',dynamicTail);
if(dynamicTail<0||dynamicEnd<0)throw Error('Missing dynamic main boundary');
const unifiedStaticTail=h.slice(dynamicTail,dynamicEnd);
h=h.slice(0,dynamicTail)+'    }'+h.slice(dynamicEnd);
replace('}else if(uProperPairs[rayPair]!=0){','}else{');
replace('// Exact developed charts at a simple zero of b(s).',read('hamilton.glsl')+'\n'+read('thin-rim.glsl')+'\n'+read('thin-reference.glsl')+'\n'+read('thin.glsl')+'\n// Exact developed charts at a simple zero of b(s).');
replace('q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);','q+=v*tp;lengthRay+=tp;rayTime+=rayDT*tp;if(uParams.y==0.&&uParams.z==0.){if(!ptCross(q,v,rayTime,rayDT,rayScale,hitMouth)){singular=true;break;}events+=2;continue;}externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);');
const appMarker='<script>\n/* WebGL';let last=h.lastIndexOf('<script>');h=h.slice(0,last)+'<script>\n'+read('core.js')+'\n'+read('geometry.js')+'\n'+read('thin.js')+'\n'+read('thin-critical.js')+'\n'+read('thin-rim.js')+'\n'+read('validation.js')+'\n'+read('bodies.js')+'\n</script>\n'+h.slice(last);
replace("const VERSION='disc-portal-studio-3.4.0';","const VERSION='disc-portal-proper-time-3.8.4';");
replace('q:camera.state.q.slice(),dev:', 'q:camera.state.q.slice(),thinContact:camera.state.thinContact,dev:');
replace('Number.isFinite(a)&&a>0','Number.isFinite(a)&&a>=0');
replace('Object.values(k.params).some(x=>!(Number.isFinite(x)&&x>=.001&&x<=1000))','Object.entries(k.params).some(([name,x])=>!(Number.isFinite(x)&&x>=(name==="R"?.001:0)&&x<=1000))');
replace('g.R>0&&g.a>0&&g.h>0','g.R>0&&((g.a>0&&g.h>0)||(g.a===0&&g.h===0))');
replace('function nextEvent(f,tau,dir,g){','function nextEvent(f,tau,dir,g,skip=null){');
replace('if(d< -tol)continue;const x=P[1]+d*V[1]', 'if(d< -tol||(g.a===0&&i===skip&&d<=tol))continue;const x=P[1]+d*V[1]');
replace('const event=nextEvent(f,tau,dir,g),seg=', 'const event=nextEvent(f,tau,dir,g,g.a===0?startMouth:null),seg=');
replace('id="pa" type="number" min="0.001"','id="pa" type="number" min="0"');
replace('id="ph" type="number" min="0.001"','id="ph" type="number" min="0"');
replace('<div class="rangeEnds"><span>0.01</span><span>10</span></div>','<div class="rangeEnds"><span>0.01</span><span>10</span></div><button id="thinLimit" title="a、h 同时取零；直接计算薄层的透射、反射和频移">a = h = 0 · 零厚度极限</button>');
replace("$('modeStatic').onclick=", "$('thinLimit').onclick=()=>{try{setParameters({a:0,h:0});}catch(e){toast(e.message);}};\n$('modeStatic').onclick=");
replace("if(!(Number.isFinite(x)&&x>=.001&&x<=1000))throw new Error(k+","if(!(Number.isFinite(x)&&x>=(k==='R'?.001:0)&&x<=1000))throw new Error(k+");
replace("k+' 必须是 0.001 至 1000 范围内的正数。'","k+' 超出允许范围；R 必须为正，a、h 可同时为零。'");
replace('  const old=geometry,oldP=params,oldState=old.canonical(camera.state);',"  if(Number(values.a)===0||Number(values.h)===0){next.a=0;next.h=0;}else if(params.a===0&&params.h===0){if(next.a>0&&next.h===0)next.h=.4*next.a;if(next.h>0&&next.a===0)next.a=2.5*next.h;}if(next.a===0&&camera.state.chart!==0)throw Error('零厚度门没有内部坐标点；请先把相机移到门外');\n  const old=geometry,oldP=params,oldState=old.canonical(camera.state);");
replace('logPosition(params[k],...ranges[k])','params[k]===0?0:logPosition(params[k],...ranges[k])');
replace("const ci=geometry.coneInfo();","const ci=params.h===0?null:geometry.coneInfo();");
replace("function syncRayModeUI(){","function syncRayModeUI(){syncLightPathHint();");
replace("function syncObjectTexture(){",read('app.js')+'\nfunction syncObjectTexture(){');
replace("const result=PortalCollision.validate(geometry.mouths,params.R,params.a);","const result=ProperPortal.validate(geometry);");
replace("function compileScene(objects){","function compileScene(objects){ProperPortal.setup(geometry);");
replace("const ranges={R:","ProperPortal.release=info=>{if(info?.texture&&gl){gl.deleteTexture(info.texture);info.texture=null;}};\nconst ranges={R:");
replace('params=next;geometry=makeGeometry(params);camera.geometry=geometry;','ProperPortal.release(geometry.proper);params=next;geometry=makeGeometry(params);camera.geometry=geometry;');
replace('for(const s of r.segments)all.push','ProperPortal.checkBody(geometry,o,r);for(const s of r.segments)all.push');
replace('res.push({...descriptor,chart:0,O:[ev.time,...ev.q],U,E,clock:0,clipPlanes:[],properMin:-1e18,properMax:1e18});','res.push(...properMarkerSegments({...descriptor,chart:0,O:[ev.time,...ev.q],U,E,clock:0,clipPlanes:[],properMin:-1e18,properMax:1e18},i,p));');
replace('put(13,[s.period||0,s.properPeriod||0,0,0]);put(14,[...(s.periodCenter||[0,0,0]),0]);','put(13,[s.attachedMouth!==undefined?-1:s.period||0,s.attachedMouth??s.properPeriod??0,0,0]);put(14,[...(s.attachedPosition||s.periodCenter||[0,0,0]),0]);');
replace('const box=P.bounds(tr,params.R+params.a);','const box=P.bounds(tr,params.R+params.a+params.R);');
replace("const next=JSON.parse(JSON.stringify(old));next[m]={...next[m],center:o.position.map((x,j)=>x-o.time*o.velocity[j]),velocity:o.velocity,basis:sceneMath.basis(o.angles),clock:o.proper-o.time/g};","const next=JSON.parse(JSON.stringify(old));next[m]={...next[m],center:o.position.map((x,j)=>x-o.time*o.velocity[j]),velocity:o.velocity,basis:sceneMath.basis(o.angles),clock:o.proper-o.time/g};const motionSpec=readMotionEditor(o.proper);if(motionSpec)next[m].motion=motionSpec;else delete next[m].motion;");
replace("const id=$('objectSelect').value;let o;","const id=$('objectSelect').value;let o;if($('editMotion'))motionEditorRead(id);");
replace("$('editorHint').textContent='门中心在参考外部时刻的位置；固有时指定该事件对应的通道时间。朝向在门静止系固定。整个惯性世界管须与另一门及所有固定物体分离。';","if(ProperPortal.setup(geometry).tracks[Number(id.slice(5))].active){const s=geometry.proper.tracks[Number(id.slice(5))].centerAt(t),v=s.F[0].slice(1).map(x=>x/s.F[0][0]),B=s.F.slice(1).map(e=>PortalMotion.inverseBoost(e,v).slice(1));o={chart:0,position:s.z.slice(1),velocity:v,angles:sceneMath.angles(B),time:t,proper:s.tau};}$('editorHint').textContent='两端以中心固有钟配对。可指定任意方向的平滑固有加速度与角速度；门中心须保持类时，两扇门须彼此分离；有限厚度允许超光速翻转。';");
replace('this.geometry.advance4(this.state,this.coordinateTime,this.U,dTau,this.E)',"this.geometry.advance4(this.state,this.coordinateTime,this.U,dTau,this.E,this.mode==='free')");
replace("function updateHUD(){","function updateHUD(){syncLightPathHint();\n  const futureEnd=camera.frozen&&camera.lastAdvance?.termination==='future-incomplete';");
replace("camera.frozen?'已冻结 · ':''","futureEnd?'已终止 · ':camera.frozen?'已冻结 · ':''");
replace("camera.frozen?'FROZEN · '+camera.lastError:","futureEnd?camera.lastError:camera.frozen?'FROZEN · '+camera.lastError:");
replace("toast('相机数值状态：'+camera.lastError)","toast(futureEnd?camera.lastError:'相机数值状态：'+camera.lastError)");
replace('function drawInset(){}','function drawInset(){studio?.syncDiagramThickness();}');
{const begin=h.indexOf('  function compose(diagram,local){'),end=h.indexOf('  function composeFrame(){',begin);if(begin<0||end<0)throw Error('Missing diagram compositor');h=h.slice(0,begin)+read('diagram-thickness.js')+'\n'+h.slice(end);}
replace("uniform('uCamTime','uniform1f',camera.coordinateTime);","syncProperTexture();uniform('uCamTime','uniform1f',camera.coordinateTime);");
replace("if(fastProgram&&analyticPass&&camera.state.chart<=2&&settings.debug===0)","if(fastProgram&&analyticPass&&!ProperPortal.setup(geometry).active&&camera.state.chart<=2&&settings.debug===0)");
replace("const names=['uObjectHeads[0]'","const names=['uProperTable','uProperRanges[0]','uProperLower[0]','uProperUpper[0]','uProperPairs[0]','uProperStages','uObjectHeads[0]'");
replace("analyticShaderSource($('fragmentShader').textContent.trim())","analyticShaderSource($('inertialFragmentShader').textContent.trim())");
replace('</script>\n<script>/* Exact atlas','</script>\n<script id="inertialFragmentShader" type="x-shader/x-fragment">'+originalShader+'</script>\n<script>/* Exact atlas');
replace('>纯类空</button></div>','>纯类空 <span id="raySpaceDifference" hidden style="font-size:10px;color:#ffbf86">（此情况下光路不同）</span></button></div>');
replace("rebuildObjects(defaultSceneObjects());makeEditor();studio=createPortalStudio();","rebuildObjects(defaultSceneObjects());makeEditor();installMotionEditor();studio=createPortalStudio();");
replace("if(scene.mouths.some(m=>m.motion||m.path||m.acceleration))throw Error('physics 镜头中的门只能惯性运动；连续重新布景请使用 transition.sceneKeys');","if(scene.mouths.some(m=>m.path||m.acceleration))throw Error('运动门请使用 motion.keys 指定固有加速度与角速度');");
replace("['budget',1,512]","['budget',1,4096]");replace("clamp(settings.budget|0,1,512)","clamp(settings.budget|0,1,4096)");
replace('renderOnce:draw,','renderOnce:draw,get proper(){return ProperPortal.setup(geometry);},');
replace("function resize(){\n  const w=studioExportSize?.[0]||Math.max(2,Math.round(innerWidth)),h=studioExportSize?.[1]||Math.max(2,Math.round(innerHeight));","function resize(){\n  const dynamicScale=settings.dynamicScale??1;\n  const w=studioExportSize?.[0]||Math.max(2,Math.round(innerWidth*dynamicScale)),h=studioExportSize?.[1]||Math.max(2,Math.round(innerHeight*dynamicScale));");
replace("settings.budget=Math.round(settings.budget);","settings.dynamicScale=clamp(value.dynamicScale??settings.dynamicScale??1,.1,1);settings.transferEnabled=value.transferEnabled===true;settings.transferScale=clamp(value.transferScale??.125,.0625,.5);settings.transferTolerance=clamp(value.transferTolerance??.65,.05,2);settings.budget=Math.round(settings.budget);");
replace("syncParameters();updateHUD();return getState();","syncParameters();resizePending=true;updateHUD();return getState();");
replace("insetLastGeometryKey='';\n    }else{","insetLastGeometryKey='';resizePending=true;\n    }else{");
replace('<div class="row" id="rayModeLabel">','<div class="row"><label for="dynamicScale">输出分辨率</label><select id="dynamicScale"><option value="0.25">25%</option><option value="0.5">50%</option><option value="0.75">75%</option><option value="1" selected>100%</option></select></div><div class="row"><label for="transferQuality">光路复用</label><select id="transferQuality"><option value="0" selected>关闭 · 逐像素计算</option><option value="0.125">自动 · 1/8 光线网格</option><option value="0.25">精细 · 1/4 光线网格</option></select></div><div class="row" id="rayModeLabel">');
replace("const set=(keys,mode='loop')=>{", "$('transferQuality').onchange=()=>{const value=Number($('transferQuality').value);settings.transferEnabled=value>0;settings.transferScale=value||.125;};$('dynamicScale').onchange=()=>{settings.dynamicScale=Number($('dynamicScale').value);resizePending=true;};const set=(keys,mode='loop')=>{");
// The inertial programs are byte-for-byte original shader sources. Dynamic
// compilation, trajectory textures and dynamic per-pixel branches are absent
// from this path, including the fallback curved-ray program.
replace("info=P.setup(geometry);if(!info.packed)","info=P.setup(geometry);if(!info.active)return;if(!info.packed)");
replace("gl.shaderSource(fs,$('fragmentShader').textContent.trim())","gl.shaderSource(fs,$('inertialFragmentShader').textContent.trim())");
replace('function draw(view=null){',read('lazy-program.js')+'\n'+read('ray-map.js')+'\n'+read('gpu-startup.js')+'\nfunction draw(view=null,explicit=false){');
replace("diagnostics.contextLost=true;stopWithError", "diagnostics.contextLost=true;stopped=true;ready=false;diagnostics.stage='GPU 上下文已丢失';diagnostics.contextLostMessage=e.statusMessage||'';diagnostics.properPendingCompiles=Object.entries(properCompiles).map(([kind,c])=>({kind,elapsedMS:performance.now()-c.start,parallel:!!c.parallel}));if(diagnostics.properCompileState){diagnostics.properCompileState={...diagnostics.properCompileState,lost:true,elapsedMS:properCompile?performance.now()-properCompile.start:undefined};}if(diagnostics.properFirstFrame?.phase==='submitted')diagnostics.properFirstFrame.lost=true;if(diagnostics.properWarmup?.phase==='submitted')diagnostics.properWarmup.lost=true;diagnostics.properPreparing=false;diagnostics.properCompiling=false;properCompileNotice(false);stopWithError");
replace('function drawPass(passProgram,passLocations,view){','function drawPass(passProgram,passLocations,view,submit=null){');
replace('  gl.drawArrays(gl.TRIANGLES,0,3);locations=originalLocations;', '  if(ProperPortal.setup(geometry).active)properMapUniforms(view);if(submit)submit();else gl.drawArrays(gl.TRIANGLES,0,3);locations=originalLocations;');
replace('  }else drawPass(program,locations,view);','  }else if(ProperPortal.setup(geometry).active){if(ensureProperProgram()){if(!view&&!explicit&&!properPollFirstFrame())return;diagnostics.properDrawStage=geometry.proper.thin?"thin-direct":"finite";if(!drawProperMapped(view))drawPass(properProgram,properLocations,view);if(!view)properFrameSubmitted();}else{if(view)gl.disable(gl.SCISSOR_TEST);return;}}else drawPass(program,locations,view);');
replace('renderOnce:draw,get proper()', 'renderOnce(view=null){return draw(view,true);},prepareRenderer:prepareProperRenderer,get proper()');
replace('  if(studio?.timeline){resetInput();', '  if(geometry.proper?.active&&!ensureProperProgram()){lastFrame=now;raf=requestAnimationFrame(tick);return;}if(!geometry.proper?.active&&properCompile)properCompileNotice(false);\n  if(studio?.timeline){resetInput();');
replace('    const expanded=record.shot.diagram?', '    if(geometry.proper?.active&&!ensureProperProgram())return {pending:true,time:api.time};\n    const expanded=record.shot.diagram?');
replace('api.getFrame=()=>{if(!frozenActive', "api.getFrame=()=>{if(geometry.proper?.active&&!ensureProperProgram())throw Error('运动门渲染器仍在准备，请等待准备完成');if(!frozenActive");
replace('api.seek(start+i/fps);const frame=', 'api.seek(start+i/fps);if(geometry.proper?.active){await prepareProperRenderer();api.seek(start+i/fps,true);}const frame=');
replace('<option value="512" selected>512 步上限</option>','<option value="512" selected>512 步</option><option value="1024">1024 步</option><option value="2048">2048 步</option><option value="4096">4096 步</option>');
replace('<details><summary>度规、坐标片与推进</summary>','<details><summary>固有时运动门</summary><div class="formula">τ = 两端中心的固有钟读数\ng = −L² dτ² + |dy + (ω×y)dτ|² + dw²\nL = 1 + a·y\na = (1−f)a_A + f a_B，ω = (1−f)ω_A + f ω_B\nf = 10u³−15u⁴+6u⁵，u = (s+πh/2)/(πh)</div><p>加速度与角速度先按门的拼接变换到共同标架。外部保持闵氏时空，门口事件由中心世界线及洛伦兹标架映射。惯性极限严格恢复原版固有时拼接；内部度规不储存平动位移或累计翻转角。两端的钟差与标架输运保留其物理历史。</p><p>在“场景精确指定”中选择一扇门，使用运动预设或编辑关键点。a 与 omega 是瞬时共动标架的三分量；正交方向可同时平动、转动、加速。关键点间采用五次平滑插值。“简谐振动”以振动中心参考系时间 T 指定法向位移 x=A[1−cos(2πT/P)]，从端点出发；amplitude=A 为振幅（米），period=P 为该参考系周期（秒），tau 为起始固有钟。固有加速度按相对论关系计算，该选项仅支持无限循环。关键点运动支持单次运动与无限循环，预设默认循环。无限循环延伸到正、负固有时，保持光线的过去历史一致；首尾控制量须相同。同轴翻转保留任意累计角度；有平动加速度的循环必须回到同一速度和朝向，周期净位移连续累加而不重置位置。单次运动首尾控制量为零，外侧惯性延续。门内须有 1+a·y &gt; 0。有限厚度允许超光速翻转。零厚度允许超光速滚转，法向扫速须低于局部光速。反向追光时，局部频率达到相机频率的 64 倍时以纯黑结束，降到 1/64 时以纯白结束。这是显示近似，后续频移可能逆转。动态场景允许 0&lt;h&lt;a 或 a=h=0，并验证门体分离。零厚度采用默认比例趋零的解析动量散射：保留频移，区分透射与反射；精确门沿按 a/h=2.5 的缩放截面求解；临界出口与内部二重根分别选择有限厚度分支，不再一律拒绝。静止等匀速翻转门扫过、另一端静止时，固定外部初值的极限是反射。法向运动的标架输运使用解析洛伦兹变换，普通转向点使用解析端点值。其余临界分支用逐级减小厚度的参考计算核对；没有收敛证据时明确报告未验证，不把它说成已证明不唯一。恰好从退化接缝开始且缺少侧别的初值仍需补充侧别信息。动态默认以完整输出分辨率绘制；光路复用只插值过门后的时空事件与四动量，出射后的物体求交、纹理和频移仍逐像素计算。跨分支、门内有物体或误差估计超过阈值时回退完整积分。可关闭复用或选精细网格；零厚门直接全分辨率解析追踪，不另编译光路采样程序。输出分辨率另可调 25%–100%。惯性场景保持原版路径。</p><p>有限厚度光线按完整含时哈密顿方程积分，正面与门沿分别简化；自由相机按完整四维联络和平行输运推进。保留光线时间和频率，不冻结门的姿态。类空与类光路径一般不同。运动门的有限厚度、零厚度渲染器分别按需异步编译，缓存由浏览器管理；浏览器或显卡驱动更新、源码变化后可能需要重新准备。快速缓存读取不显示编译提示。</p><p>v3 的有限刚体世界管仍用于惯性通道；会进入含时通道的刚体初始化会被明确拒绝。弹性立方体穿越、变形和潮汐显示在 <a href="portal_realtime_dynamic_v4.html">v4 实验场景</a>。</p></details><details><summary>惯性场景：度规、坐标片与推进</summary>');
h=h.replace(/(<script id="fragmentShader"[^>]*>)([\s\S]*?)(<\/script>)/,(_,a,shader,b)=>{const full=require('./unified-shader.cjs')(shader,unifiedStaticTail),thin=require('./split-shader.cjs')(full).thin,regular=require('./unified-regular.cjs')(full),split=require('./ray-map.cjs')({finite:regular,thin});return a+split.finite+b+'\n<script id="mapFiniteVertexShader" type="x-shader/x-vertex">'+split.mapVertex+'</script>'+['thin','mapFinite','mapThin','resolve'].map(kind=>'\n<script id="'+kind+'FragmentShader" type="x-shader/x-fragment">'+split[kind==='resolve'?'resolver':kind]+'</script>').join('');});
h=require('./units-build.cjs')(h);
h=require('./unified-build.cjs')(h);
replace('const settings={', 'const settings={transferEnabled:false,');
h=require('./common-flat-build.cjs')(h);
h=require('./interaction-build.cjs')(h);
h=require('./degenerate-build.cjs')(h);
h=require('./clean-runtime.cjs')(h);
h=require('../material-view/build.cjs')(h);
fs.writeFileSync(path.join(root,'portal_realtime_v3_3.html'),h);console.log('Built v3.3 unified HTML with material display');
