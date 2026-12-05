const fs=require('fs'),path=require('path'),vm=require('vm'),read=p=>fs.readFileSync(path.join(__dirname,p),'utf8').replace(/\r\n/g,'\n');
module.exports=function(html){
 let h=html.replace(/\r\n/g,'\n');
 const rep=(a,b)=>{if(!h.includes(a))throw Error('Unified host anchor: '+a.slice(0,100));h=h.replace(a,()=>b);};
 const between=(a,b,value)=>{const start=h.indexOf(a),end=h.indexOf(b,start);if(start<0||end<0)throw Error('Unified host section: '+a);h=h.slice(0,start)+value+'\n'+h.slice(end);};
 const scripts=new Map([...h.matchAll(/<script id="([^"]+)"[^>]*>([\s\S]*?)<\/script>/g)].map(m=>[m[1],m[2]]));
 const context=vm.createContext({$:id=>({textContent:scripts.get(id)})});
 for(const p of ['units-app.js','../elastic-view/app.js','../elastic-view/resolve.js','../elastic-view/map.js','../elastic-view/orbit.js','../elastic-view/raster.js'])vm.runInContext(read(p).replace("const source=$('elasticSurfaceShader').textContent;","const source=elasticSurfaceSource();"),context);
 // Sources are generated once by the build. Runtime settings never generate GLSL.
 const trace=context.unitsShader(scripts.get('fragmentShader'));
 const solidTrace=context.elasticShader(context.elasticOrbit(trace.replace('float ts=chart>=3?FAR:scene4','float ts=chart==3?FAR:scene4')));
 const map=context.elasticMap(context.unitsShader(scripts.get('mapFiniteVertexShader')));
 const resolve=context.unitsShader(scripts.get('resolveFragmentShader'));
 const resolveSolid=context.elasticShader(context.elasticOrbit(resolve));
 const singular=context.unitsShader(scripts.get('inertialFragmentShader')).replace('  // Mutually exclusive visible statuses:', '  if(uDebug==6){outColor=vec4(rayTime,q);return;}if(uDebug==7){outColor=vec4(rayDT,v)*rayScale;return;}\n  // Mutually exclusive visible statuses:');
 const sources={fragmentShader:trace,solidFragmentShader:solidTrace,thinFragmentShader:context.unitsShader(scripts.get('thinFragmentShader')),singularFragmentShader:singular,mapFiniteVertexShader:map,resolveFragmentShader:resolve,resolveSolidFragmentShader:resolveSolid,unifiedRasterVertex:context.elasticRasterSource(true).replace('void main(){','void main(){if(uSolidSize.x==0){gl_Position=vec4(2.,2.,2.,1.);return;}'),unifiedRasterFragment:context.elasticRasterSource(false),unifiedDirectFragment:context.elasticDirectSource()};
 for(const id of ['mapFiniteFragmentShader','mapThinFragmentShader','inertialFragmentShader','elasticSurfaceShader','elasticQueryShader','elasticOrbitHitShader','elasticRasterVertex','elasticRasterFragment'])h=h.replace(new RegExp('<script id="'+id+'"[^>]*>[\\s\\S]*?<\\/script>\\n?'),'');
 for(const [id,src] of Object.entries(sources)){
  const tag=`<script id="${id}" type="x-shader/x-${id.endsWith('Vertex')||id==='mapFiniteVertexShader'?'vertex':'fragment'}">${src}</script>`;
  if(scripts.has(id))h=h.replace(new RegExp('<script id="'+id+'"[^>]*>[\\s\\S]*?<\\/script>'),()=>tag);else rep('<script id="vertexShader"',tag+'\n<script id="vertexShader"');
 }
 rep("const VERSION='disc-portal-proper-time-3.9.7';","const VERSION='disc-portal-unified-3.11.0';");
 between('function unitsShader(source){','const elasticState=',`function variantKind(kind){return kind;}
 function variantVertex(){return $('mapFiniteVertexShader').textContent;}
 function variantSource(kind){return $(({finite:'fragmentShader',solid:'solidFragmentShader',thin:'thinFragmentShader',singular:'singularFragmentShader',resolve:'resolveFragmentShader',resolveSolid:'resolveSolidFragmentShader',elasticRasterUnits:'unifiedRasterFragment',elasticDirectUnits:'unifiedDirectFragment'})[kind]).textContent;}
 function ensureUnitsInertial(){return true;}
 `);
 // Remove unused runtime code generators, retaining the geometry/display code.
 between('function elasticShader(s){','function solidTexture(', '');
 between('function elasticResolve(source){','// One extra transfer output', '');
 between('function elasticMap(source){','async function elasticLoadMicro(', '');
 between('function elasticOrbit(source){','// A temporary no-input continuation', '');
 between('function elasticSurfaceSource(){','function elasticRasterEligible(){',`function elasticRasterSource(vertex){return $(vertex?'unifiedRasterVertex':'unifiedRasterFragment').textContent;}`);
 rep('function unitsPrepareFrame(){if(lightC()===1&&!elasticState?.dataset){unitsEpoch=0;return;}','function unitsPrepareFrame(){');
 rep('if(!unitsEpoch&&!elasticState?.dataset&&lightC()===1){syncProperTexture();return;}if(!info.active)return;','');
 rep('function packUnitsScene(){if(lightC()===1&&!elasticState?.dataset)return;','function packUnitsScene(){');
 rep('info=P.setup(geometry);if(!info.active)return;','info=P.setup(geometry);');
 rep("if(lightC()!==1&&!ProperPortal.setup(geometry).active){const variant=properPrograms[passProgram===fastProgram?'analyticUnits':'inertialUnits'];if(!variant)return;passProgram=variant.program;passLocations=variant.locations;}\n  ",'');
 rep('if(ProperPortal.setup(geometry).active)properMapUniforms(view);','properMapUniforms(view);');
 rep("const outputs=elasticState?.dataset?4:3;","const outputs=4;");
 rep("(kind.includes('Solid')?['outColor','properOutK','properOutMeta','properOutSolid']:['outColor','properOutK','properOutMeta'])","['outColor','properOutK','properOutMeta','properOutSolid']");
 between('function ensureProperKind(kind){','let properFirstFrameFence=',read('unified-runtime.js'));
 between('  if(fastProgram&&analyticPass', '  if(view)gl.disable(gl.SCISSOR_TEST);',`  if(!ensureProperProgram())return;
  if(!view&&!explicit&&!properCanSubmit())return;
  diagnostics.properDrawStage='unified';
  if(!elasticDrawRaster(view)&&!drawProperMapped(view))drawPass(properProgram,properLocations,view);
  if(!view)properFrameSubmitted();
  if(!view&&!explicit)properQueueSubmitted();
 `);
 // Sampling is shared by all regular finite scenes; exceptional geometry has
 // its own exact solver and does not interpolate across a critical branch.
 rep(" if(geometry.proper.thin){diagnostics.transferResolution=null;diagnostics.transferBypass='thin-analytic';return false;}\n"," if(!['finite','solid'].includes(unifiedGeometryKind())){diagnostics.transferResolution=null;diagnostics.transferBypass=unifiedGeometryKind();return false;}\n");
 rep("properPrograms[geometry.proper.thin?'mapThin':'mapFinite']","properPrograms.mapFinite");
 rep('const resolve=properPrograms.resolve,map=', 'const resolve=properPrograms[elasticState.dataset?\'resolveSolid\':\'resolve\'],map=');
 rep("if(kind==='resolve'||kind==='elasticDirectUnits'){", "if(kind==='resolve'||kind==='resolveSolid'||kind==='elasticDirectUnits'){");
 rep('const mapped=!view&&settings.transferEnabled!==false&&properPrograms.mapFinite&&properPrograms.resolve;', 'const mapped=!view&&settings.transferEnabled!==false&&properPrograms.mapFinite&&properPrograms.resolveSolid;');
 rep('drawPass(properPrograms.resolve.program,properPrograms.resolve.locations,view,()=>elasticDrawTiles(view))','drawPass(properPrograms.resolveSolid.program,properPrograms.resolveSolid.locations,view,()=>elasticDrawTiles(view))');
 // Submit the fixed programs together; exercise output pipelines serially.
 between('    const t0=performance.now(),vs=gl.createShader', '    gl.disable(gl.DEPTH_TEST);',`    const rendererStart=performance.now();vao=gl.createVertexArray();
    await prepareProperRenderer();
    program=properProgram;locations=properLocations;
    diagnostics.rendererPrepareMS=performance.now()-rendererStart;
    diagnostics.shaderCompileMS=diagnostics.finiteCompileMS;
    diagnostics.analyticReady=true;
 `);
 between('function analyticShaderSource(source){','async function initialize(){','');
 rep("syncObjectTexture();unitsUniforms();elasticBind();","syncObjectTexture();unitsUniforms();unifiedSamplerDefaults();elasticBind();");
 rep('function drawPass(passProgram,passLocations,view,submit=null){','function drawPass(passProgram,passLocations,view,submit=null){\n  unitsPrepareFrame();');
 rep("uniform('uStep','uniform1f',settings.step);", "uniform('uCurveQuery','uniform1i',elasticState.dataset?1:0);uniform('uStep','uniform1f',settings.step);");
 rep('const width=16,height=bodySegments.length+2;', 'const width=18,height=bodySegments.length+2;');
 rep('put(15,s.periodRotation||[0,0,1,0]);', 'put(15,s.periodRotation||[0,0,1,0]);if(s.attachedMouth!==undefined){const bounds=unitsMarkerBounds(s);put(16,bounds[0]);put(17,bounds[1]);}');
 rep('candidate=elasticRasterCandidates(null),depth=',"candidate=elasticState.dataset?elasticRasterCandidates(null):{instances:new Int32Array(4),selectionKey:'empty',far:1},depth=");
 rep("const kind=geometry.proper.thin?'thin':'finite';","const kind=unifiedGeometryKind();");
 rep('惯性场景保持原版路径。','不同光速下的惯性与运动门共用有限厚度追踪程序，保留解析捷径；零厚度和退化坐标片使用预先准备的独立求解器。');
 rep('零厚门直接全分辨率解析追踪，不另编译光路采样程序。','零厚门使用预先准备的临界散射求解器，直接全分辨率解析追踪。');
 rep('运动门的有限厚度、零厚度渲染器分别按需异步编译，缓存由浏览器管理；','页面启动时统一准备追踪、采样与合成阶段；光速、门运动和厚度切换共用同一组程序，缓存由浏览器管理；');
 rep("finite:'有限厚度主程序',thin:'零厚度主程序'","finite:'通用有限厚度追踪',thin:'零厚度临界求解',singular:'退化坐标片求解',solid:'弹性体完整追踪'");
 rep("n.textContent=(first?'正在验证':'正在准备')+name", "const progress=!first&&unifiedStages?'（'+(unifiedStages.length-(diagnostics.rendererPendingStages?.length??unifiedStages.length))+'/'+unifiedStages.length+'）':'';n.textContent=(first?'正在验证':'正在准备')+progress+name");
 rep('// not block the UI. Inertial scenes never create this program.','// not block the UI. Each fixed stage is compiled once during startup.');
 rep('geometry,camera,gl,program,fastProgram,fastLocations={},analyticPass=true,vao','geometry,camera,gl,program,vao');
 rep('setAnalyticPass(v){analyticPass=!!v;}','setAnalyticPass(v){/* Legacy hook: analytic shortcuts are now inside the shared tracer. */}');
 rep('编译零测地线着色器并建立相机标架。','正在准备完整渲染程序组。首次启动需要编译；完成后切换光速和门运动无需重新编译。');
 between('// Generate the analytic program from the same equations/material code.','async function initialize(){','// Initialize every fixed stage before accepting scene changes.');
 rep('function draw(view=null,explicit=false){',read('frame-pacing.js')+'\nfunction draw(view=null,explicit=false){');
 rep('  draw();if(studio)studio.live();','  const previousFrame=frameCount;draw();if(studio&&frameCount!==previousFrame)studio.live();');
 return require('./diagram-cache.cjs')(h);
};
