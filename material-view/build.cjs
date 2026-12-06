// Material display stage in the single official v3.3 build pipeline.
const fs=require('fs'),path=require('path'),vm=require('vm');
const here=__dirname,root=path.dirname(here),read=p=>fs.readFileSync(path.join(root,p),'utf8').replace(/\r\n/g,'\n');
module.exports=function materialBuild(input){
let h=input.replace(/\r\n/g,'\n');
const rep=(a,b)=>{if(!h.includes(a))throw Error('Material build anchor: '+a.slice(0,100));h=h.replace(a,()=>b);};
function replaceFunction(source,name,body){const start=source.indexOf('function '+name+'(');if(start<0)throw Error('Missing '+name);const open=source.indexOf('{',start);let end=open+1,depth=1;while(depth&&end<source.length){if(source[end]==='{')depth++;if(source[end]==='}')depth--;end++;}return source.slice(0,start)+body+source.slice(end);}
function glslFunction(source,name,body){const start=source.search(new RegExp('\\b(?:void|bool|float|vec[234]|int|PM|PG) '+name+'\\('));if(start<0)throw Error('Missing GLSL '+name);const open=source.indexOf('{',start);let end=open+1,depth=1;while(depth){if(source[end]==='{')depth++;if(source[end]==='}')depth--;end++;}return source.slice(0,start)+body+source.slice(end);}
const scripts=new Map([...h.matchAll(/<script id="([^"]+)"[^>]*>([\s\S]*?)<\/script>/g)].map(m=>[m[1],m[2]]));
// Generate the material variant from the CURRENT ordinary tracer. In particular
// do not apply elasticOrbit: pmAt/pmHit/pgFlow remain the ordinary implementations.
let surface=read('elastic-view/surface.glsl');
surface=surface.replace('uSolidMaterial,uSolidTree,uSolidFine','uSolidMaterial,uSolidFine');
surface=read('material-view/curve.glsl')+'\n'+surface;
surface=glslFunction(surface,'esEvent',read('material-view/event.glsl').trim());
for(const [i,q] of ['qa','qb','qc','qd','qe','qf'].entries()){
 const f=i<3?'frame':'frame+1';
 surface=surface.replace('esEvent('+q+','+f+',chart)','materialNodeEvent(ids.'+'xyz'[i%3]+','+q+','+f+',chart)');
}
surface=surface.replace(' if(!(g.w>1.e-12))return false;vec3 velocity=', ' if(!(g.w>1.e-12))return false;if(matCurve)return matSimplex(part,X,A,e,f,g,limit,hit,weights,normal);vec3 velocity=');
surface=surface.replace(' bvec4 zero=lessThan(abs(K)',` if(matCurve){
  vec4 a=X+matLow,b=X+matHigh;enter=0.;leave=min(limit,matLength);
  return !any(greaterThan(lo,hi))&&!any(greaterThan(lo,b+vec4(2.e-6)))&&!any(lessThan(hi,a-vec4(2.e-6)));
 }
 bvec4 zero=lessThan(abs(K)`);
surface=glslFunction(surface,'esCachePick','');surface=glslFunction(surface,'esCached','');
let query=read('elastic-view/query.glsl');
query=query.replace('rayPair!=0&&sceneChart!=0','rayPair!=uMaterialPair&&sceneChart!=0');
query=query.replace(' ivec3 cached;int cache=esCachePick(X,K,best,cached);if(cache==1)return;\n','').replace('while(cache==2||chart<=last)','while(chart<=last)');
query=query.replace(/  if\(cache==2\)\{[^\n]+\}\n  else if\(index<triangles\)/,'  if(index<triangles)');
query=query.replace('  if(cache==2){cache=0;if(best<before)return;}\n','');
const a=query.indexOf('   if(chart==1){'),b=query.indexOf('   triangles=index=0;continue;',a);
if(a<0||b<0)throw Error('Time-block query anchor');
// The 4D leaf bounds already select time. Test its short frame block directly,
// rather than using the old circular-orbit inverse clock formula.
query=query.slice(0,a)+`   frame=begin;endFrame=min(begin+uSolidFineSize.z,uSolidSize.y-1);
   frameBoxLow=low.xyz;frameBoxHigh=high.xyz;
   rayWindow=matCurve?X.w+vec2(matLow.w,matHigh.w):vec2(tmin,tmax);
`+query.slice(b);
query=query.replace(' float near=0.;',' vec3 frameBoxLow,frameBoxHigh;vec2 rayWindow;float near=0.;')
 .replace('   float error=tile',`   vec2 t0=materialFrameTimes(chart,frame,frameBoxLow,frameBoxHigh),t1=materialFrameTimes(chart,frame+1,frameBoxLow,frameBoxHigh);
   float timePad=2.e-4+2.e-6*max(max(abs(t0.x),abs(t0.y)),max(abs(t1.x),abs(t1.y)));
   if(max(t0.y,t1.y)<rayWindow.x-timePad||min(t0.x,t1.x)>rayWindow.y+timePad){frame++;continue;}
   float error=tile`)
 .replace('float before=best;esTriangle(tri,ids,lod,hitFrame,hitChart,X,K,best);','float before=best;esTriangle(tri,ids,lod,hitFrame,hitChart,X,K,best);if(matCurve&&best<before)matBound(best/matLength);');
surface=surface.slice(0,surface.indexOf('void esQuery('))+query+'\n'+surface.slice(surface.indexOf('void esSurface('));
surface=surface.replace('uniform vec2 uSolidRange,uSolidMotion; // center speed, angular speed\nuniform vec4 uSolidGeometry; // radius, exit X, entry X, axial roll','uniform vec2 uSolidRange;\nuniform int uMaterialPair;');
surface=surface.replace('uniform vec4 uSolidTime; // first tau, dt, camera phase, gamma-1','uniform vec3 uSolidTime; // first proper time, sample interval, observer phase');
surface=surface.replace('uniform ivec4 uSolidWork; // simplex parts, barycentric vertices, prism vertices, transparency layers','uniform ivec2 uSolidWork; // simplex parts, barycentric vertices');
surface=surface.replace('pgMetric(0,1,','pgMetric(uMaterialPair,1,');
// A list entry describes a disjoint stackless subtree. Empty tile lists are
// conclusive only for the original straight observer segment.
const listHelpers=`uniform highp sampler2D uMaterialTiles;
uniform int uTileColumns;
ivec2 materialTile(){
 if(!solidDirect||uTileColumns==0)return ivec2(0,-1);
 ivec2 cell=ivec2((gl_FragCoord.xy-uViewOrigin)/32.);
 return ivec2(esTex(uMaterialTiles,cell.x+cell.y*uTileColumns).xy);
}
`;
surface=surface.replace('vec4 esEvent(',listHelpers+'vec4 esEvent(');
surface=surface.replace(' while(chart<=last){',` ivec2 list=materialTile();int cursor=0,stop=list.y<0?uSolidFineSize.x:0;
 while(chart<=last){`).replace('if(node>=uSolidFineSize.x||visits>=uSolidLoops){chart++;node=0;visits=0;continue;}',`if(node>=stop||visits>=uSolidLoops){
    if(list.y<0){chart++;node=0;}else{
     if(cursor>=list.y)break;
     vec4 entry=esTex(uMaterialTiles,list.x+cursor++);if(entry.w>best+length(ro-uCamQ)+2.e-5*max(1.,entry.w))break;
     ivec3 ref=ivec3(entry.xyz);
     node=ref.x;stop=ref.y;chart=ref.z;
    }
    visits=0;continue;
   }`);
surface=surface.replace('uniform highp isampler2D uSolidPatch,uSolidTileHeads,uSolidTileIDs;','uniform highp isampler2D uSolidPatch;').replace('uniform ivec4 uSolidTileSize;','').replace('uniform highp sampler2DArray uSolidHits;','').replace('uniform int uSolidHitLayers;','');
// Old unreachable leaf helpers refer to those removed uniforms; prune below.
surface=surface.replace('void esSurface(',read('material-view/rim.glsl')+'\nvoid esSurface(');
surface=surface.replace('bool solidDirect=false;', 'vec4 solidHitK;bool solidDirect=false;');
surface=surface.replace('esQuery(sceneChart,ro,rd,rayTime,rayDT,best);if(solidNearest)esFinish','if(uRimEnabled!=0){rmQuery(sceneChart,ro,rd,rayTime,rayDT,best);return;}if(uSolidSize.x==0)return;if(matCurve)matPrepare(uInvC/uSolidTime.y);esQuery(sceneChart,ro,rd,rayTime,rayDT,best);if(solidNearest)esFinish');
surface=surface.replace('esFinish(vec4(ro,(uSolidTime.z+rayTime*uInvC)/uSolidTime.y),vec4(rd,rayDT*uInvC/uSolidTime.y),best);','{vec4 X=vec4(ro,(uSolidTime.z+rayTime*uInvC)/uSolidTime.y),K=vec4(rd,rayDT*uInvC/uSolidTime.y);if(matCurve){float u=best/matLength;X+=u*(matC1+u*(matC2+u*matC3));K=vec4(0.);}esFinish(X,K,matCurve?0.:best);}');
surface=surface.replaceAll('(uSolidColor==1||uSolidColor==2)','(uSolidColor==1||uSolidColor==2||uSolidColor==4)');
surface=surface.replace('esQuery(sceneChart,ro,rd,rayTime,rayDT,best);if(solidNearest)', 'esQuery(sceneChart,ro,rd,rayTime,rayDT,best);solidHitK=matCurve?matDerivative(best):vec4(rayDT,rd);if(solidNearest)');
surface=surface.replace('esFinish(X,K,matCurve?0.:best);','if(sceneChart!=0){vec3 point=matCurve?X.xyz:ro+best*rd;float eventTime=matCurve?(X.w*uSolidTime.y-uSolidTime.z)/uInvC:rayTime+best*rayDT;solidHitK=pgFrame(pgMetric(rayPair,sceneChart,vec4(eventTime,point)),solidHitK);}esFinish(X,K,matCurve?0.:best);');
surface=surface.replace('emitterFrequency(K,solidU,rayScale)','emitterFrequency(solidHitK,solidU,rayScale)');
const ctx=vm.createContext({$:id=>({textContent:id==='elasticSurfaceShader'?surface:scripts.get(id)})});
vm.runInContext(read('elastic-view/resolve.js'),ctx);vm.runInContext(read('elastic-view/app.js'),ctx);
let trace=ctx.elasticShader(scripts.get('fragmentShader').replace('float ts=chart>=3?FAR:scene4','float ts=chart==3?FAR:scene4'));
// The ray segment has already been integrated. Query the same chord on rim and
// back-face charts as well; never change the metric to draw the saved geometry.
trace=trace.replace('float ts=chart==3?FAR:scene4','float ts=scene4').replaceAll('if(chart!=3&&ts<=dt)','if(ts<=dt)');
// Expose one already accepted transport step at a time without changing h.
// The ordinary no-data program remains byte-for-byte unchanged.
trace=trace.replace(/  if\(uCurveQuery!=0\)\{[^\n]+\}\n/,'').replace('if(uCurveQuery!=0||abs(Q.x)>=HALFPI||abs(Q.y)>=HALFPI)break;','if(abs(Q.x)>=HALFPI||abs(Q.y)>=HALFPI)break;');
trace=trace.replace(/  if\(segmentOnly\)\{float q=sqrt\(uStep\/\.1\);[^\n]+\}\n/,'');
trace=trace.replace('pgStaticTransit(q,v,rayDT,uBudget-iter,Q,V,dt,pgStepCount);','pgStaticTransit(q,v,rayDT,1,Q,V,dt,pgStepCount);');
trace=trace.replace('bool segmentOnly=uCurveQuery!=0||(chart!=3&&uObjectHeads[chart+2*rayPair]<uObjectCount);','bool segmentOnly=true;');
trace=trace.replace('uniform int uCurveQuery;','');
trace=trace.replace('solidDirect=events==0&&chart==0;',`matCurve=chart!=0&&(chart==3||uProperPairs[rayPair]!=0)&&dt>0.&&dt<FAR*.5;
    if(matCurve){matLength=dt;matStart=vec4(rayTime,q);matEnd=Z;matD0=pgCoord(pgMetric(rayPair,chart,matStart),vec4(rayDT,v));matD1=pgCoord(pgMetric(rayPair,chart,Z),frame);}
    solidDirect=events==0&&chart==0;`);
trace=trace.replace('shadeDistance=ts;shadeLength=lengthRay;','if(solidNearest&&matCurve)shadeK=matDerivative(ts);shadeDistance=ts;shadeLength=lengthRay;');
trace=trace.replace('int nextRow=uObjectHeads[chart==0?0:chart+2*rayPair],copy=-1;','int nextRow=chart==3?uObjectCount:uObjectHeads[chart==0?0:chart+2*rayPair],copy=-1;');
// Transparency is resolved within the accepted segment, without restarting
// transport from a hit. Remove both old outer-loop continuation blocks.
for(let k=0;k<2;k++){
 const at=trace.indexOf('if(solidNearest&&solidOpacity<.9999){');if(at<0)throw Error('Transparency anchor');
 const open=trace.indexOf('{',at);let end=open+1,depth=1;while(depth){if(trace[end]==='{')depth++;if(trace[end]==='}')depth--;end++;}trace=trace.slice(0,at)+trace.slice(end);
}
const oldQuery='float ts=scene4(chart,q,shadeK.yzw,rayTime,shadeK.x);if(solidNearest&&matCurve)shadeK=matDerivative(ts);';
if(!trace.includes(oldQuery))throw Error('Segment query anchor');
trace=trace.replace(oldQuery,'vec4 queryK;float ts=materialSegment(chart,q,shadeK.yzw,rayTime,shadeK.x,solidRayLimit,rayScale,queryK);shadeK=queryK;if(materialQueryFailed){failed=true;break;}');
const faceBlock=`      float faceExit=abs(v.z)>1.e-12?max(((v.z>0.?L:-L)-q.z)/v.z,0.):FAR;
      float aa=dot(v.xy,v.xy),bb=dot(q.xy,v.xy),cc=min(dot(q.xy,q.xy)-uParams.x*uParams.x,0.);
      float tr=aa>1.e-20?max((-bb+sqrt(max(bb*bb-aa*cc,0.)))/aa,0.):FAR;
      float dt=min(faceExit,tr);`;
if(!trace.includes(faceBlock))throw Error('Analytical face segment anchor');
trace=trace.replace(faceBlock,'');
trace=trace.replace('    solidDirect=events==0&&chart==0;',`    float faceExit=FAR,tr=FAR;
    if((chart==1||chart==2)&&uProperPairs[rayPair]==0){${faceBlock.replace('float faceExit=','faceExit=').replace('float tr=','tr=').replace('float dt=','dt=')}}
    solidDirect=events==0&&chart==0;`);
// Composite the saturated background behind foreground material layers.
trace=trace.replace('outColor=vec4(vec3(endpoint),1.);return;',`
    vec3 bg=vec3(endpoint);
    if(solidTransmission<1.){
      float alpha=1.-solidTransmission;
      vec3 fg=1.-exp(-max(solidAccum/alpha,vec3(0.))*uExposure);
      bg=mix(displayCurve(pow(fg,vec3(1./2.2))),bg,solidTransmission);
    }
    outColor=vec4(bg,1.);return;`);
trace=trace.replace('void main(){',read('material-view/segment.glsl')+'\nvoid main(){');
// The ordinary empty-face shortcut only knows ordinary objects. Material
// queries must see that same analytical face segment on the next iteration.
const skip=trace.indexOf('      // A disk is convex:');const skipEnd=trace.indexOf('    }else if(chart==3||uProperPairs[rayPair]!=0){',skip);
if(skip<0||skipEnd<0)throw Error('Empty face shortcut anchor');trace=trace.slice(0,skip)+trace.slice(skipEnd);
// Both the internal normal and emitting four-velocity must be in the local
// orthonormal frame. rmQuery performs that conversion for every finite chart.
trace=require('../proper-portal/prune-shader.cjs')(trace);
trace=trace.replace('// Exact first-segment intersections, rasterized once per view. Distances are\n// measured from the original eye, including after transparent continuation.\n// Exhausting the depth layers falls back to the hierarchy, never to a miss.','').replace('shared by cache recovery and BVH queries','shared by the material BVH leaves');
function shader(id,src){const re=new RegExp('(<script id="'+id+'"[^>]*>)[\\s\\S]*?(</script>)');if(!re.test(h))throw Error(id);h=h.replace(re,(_,a,b)=>a+src+b);}
shader('solidFragmentShader',trace);
// Keep the observer-ray construction and final shading identical. Only the
// exterior visibility pass can terminate here. A nearer mouth leaves the
// stencil clear so the ordinary transport program handles that pixel.
const mainStart=trace.lastIndexOf('void main(){');
const directStart=trace.indexOf('  float axisK=',mainStart);
const finalShade=trace.indexOf('  if(done&&nearestRow>=0)shadeObjectHit',directStart);
if(directStart<0||finalShade<0)throw Error('Exterior visibility shader anchors moved');
let direct=trace.slice(0,directStart)+`
  vec3 col=vec3(0.);bool done=true,failed=false,singular=false,unresolvedMouth=false;
  float lengthRay=0.,rimLength=0.,maxError=0.,shadeLength=0.;int events=0,rimSteps=0,coneSteps=0,totalSteps=1;
  solidDirect=true;solidLODFootprint=dot(uCamU.yzw,uCamU.yzw)<1.e-18?.3*uTanHalfFov/uResolution.x:0.;
  nearestAttached=false;nearestReading=0.;nearestAttachedGlyph=0.;
  vec4 shadeK;float shadeDistance=materialSegment(0,q,v,rayTime,rayDT,FAR,rayScale,shadeK);
  if(materialQueryFailed)discard;
  mouthUnresolvedDistance=FAR;
  for(int m=0;m<uMouthCount;m++){
   float portal=pmHit(q,v,rayTime,rayDT,m,shadeDistance);
   if(portal<shadeDistance||mouthUnresolvedDistance<FAR*.5&&mouthUnresolvedDistance<=shadeDistance)discard;
  }
  if(nearestRow<0){col=sky(v);sourceEnergy=max(1.e-8,-rayDT*rayScale);}
  if(shadeDistance<FAR*.5)lengthRay=shadeDistance;
`+trace.slice(finalShade);
direct=require('../proper-portal/prune-shader.cjs')(direct.replace('bool matCurve=false;', 'const bool matCurve=false;'));
const atlas=require('./atlas-program.cjs');
for(const [id,source] of [['atlasFragmentShader',trace],['atlasExteriorShader',direct]]){
 const specialized=atlas(source,glslFunction);
 rep('<script id="solidFragmentShader"', '<script id="'+id+'" type="x-shader/x-fragment">'+specialized+'</script>\n<script id="solidFragmentShader"');
}
rep('<script id="solidFragmentShader"', '<script id="materialExteriorShader" type="x-shader/x-fragment">'+direct+'</script>\n<script id="solidFragmentShader"');
let map=scripts.get('mapFiniteVertexShader');
map=map.replace('vec3 esBeamLo=vec3(FAR),esBeamHi=vec3(-FAR);bool esBeamUnsafe=false;','').replace('out vec4 properOutSolid;','').replace('void main(){properOutSolid=vec4(0.,0.,0.,-1.);','void main(){');
map=map.replace(/if\(properPathDepth==2\*uProperMapHop-1\)\{if\(chart==3\)esBeamUnsafe=true;else if\(chart==1\)\{[^\n]+?\}\}/,'');
map=map.replace(/properOutSolid=esBeamUnsafe[^;]+;/,'');
shader('mapFiniteVertexShader',map);
rep("['outColor','properOutK','properOutMeta','properOutSolid']","['outColor','properOutK','properOutMeta']");
rep('const outputs=4;','const outputs=3;');
rep('const properMapUnit=i=>i===3?8:2+i;','const properMapUnit=i=>2+i;');
rep("uniform('uTransferSolid','uniform1i',8);",'');
// Material pre-rasterization used the retired orbit coordinate map. All
// numerical data now uses the same scene mapping and conservative view cover.
for(const id of ['resolveSolidFragmentShader','unifiedRasterVertex','unifiedRasterFragment','unifiedDirectFragment'])h=h.replace(new RegExp('<script id="'+id+'"[^>]*>[\\s\\S]*?</script>\\n?'),'');
const rasterStart=h.indexOf('let elasticRasterTarget='),rasterEnd=h.indexOf('function syncProperTexture(){',rasterStart);
if(rasterStart<0||rasterEnd<0)throw Error('Raster runtime boundary');h=h.slice(0,rasterStart)+h.slice(rasterEnd);
h=replaceFunction(h,'elasticTiles','');
rep('elasticRasterDispose();','');rep('elasticBind();elasticTiles(view);elasticRasterBind();','elasticBind();');
rep("if(kind==='elasticRasterUnits'){elasticRasterWarmup(entry);}else if(kind==='mapFinite'){","if(kind==='mapFinite'){");
rep("if(kind==='resolve'||kind==='resolveSolid'||kind==='elasticDirectUnits'){","if(kind==='resolve'){");
rep("(kind==='elasticRasterUnits'?elasticRasterSource(true):feedback?variantVertex(kind):$('vertexShader').textContent).trim()","(feedback?variantVertex(kind):$('vertexShader').textContent).trim()");
rep("if(submit)submit();else if(elasticState.dataset&&!properMapPass)elasticDrawTiles(view);else gl.drawArrays(gl.TRIANGLES,0,3);","if(submit)submit();else gl.drawArrays(gl.TRIANGLES,0,3);");
rep("if(!elasticDrawRaster(view)&&!drawProperMapped(view))drawPass(properProgram,properLocations,view);","materialDraw(view);");
rep("if(properTransferSupported())unifiedStages.push('mapFinite','resolve','resolveSolid');","if(properTransferSupported())unifiedStages.push('mapFinite','resolve');");
rep("  if(gl.getExtension('EXT_color_buffer_float'))unifiedStages.push('elasticRasterUnits','elasticDirectUnits');",'');
rep("  if(kind.startsWith('elastic')){properPrograms[kind]={disabled:true};diagnostics.elasticRasterDisabled=kind+': native compiler failure';return true;}\n",'');
h=h.replace(/(?:finiteUnitsSolid|elasticRasterUnits|elasticDirectUnits|resolveSolid):'[^']*',?/g,'');
rep("uniform('uElasticEnabled','uniform1i',elasticState.dataset?1:0);",'');
rep("['uSolidPatch','uSolidTileHeads','uSolidTileIDs','uSolidTriangles','uSolidLinks','uSolidRasterRecords']","['uSolidPatch','uSolidTriangles','uSolidLinks']");
rep("['uSolidHits','uTransferX','uTransferK','uTransferMeta','uTransferSolid']","['uTransferX','uTransferK','uTransferMeta']");
rep("uniform('uSolidTileSize','uniform4iv',[1,1,8,0]);",'');
h=h.replace('// The first ray segment is shared by the whole view. Rasterize conservative\n// spacetime-prism bounds, do exact local intersections and peel four layers.\n// Only pixels requiring a portal or more layers enter the large integrator.','');
rep("const resolve=properPrograms[elasticState.dataset?'resolveSolid':'resolve'],map=","const resolve=properPrograms.resolve,map=");
rep('function drawProperMapped(view){','function drawProperMapped(view){\n if(elasticState.dataset){diagnostics.transferBypass="material-exact-segments";return false;}');
h=replaceFunction(h,'variantSource',"function variantSource(kind){return $(({finite:'fragmentShader',solid:'solidFragmentShader',exterior:'materialExteriorShader',atlas:'atlasFragmentShader',atlasExterior:'atlasExteriorShader',thin:'thinFragmentShader',singular:'singularFragmentShader',resolve:'resolveFragmentShader'})[kind]).textContent;}");
rep("unifiedStages=['finite','thin','singular','solid'];","unifiedStages=['finite','thin','singular','solid','exterior','atlas','atlasExterior'];");
h=replaceFunction(h,'unitsUniforms',"function unitsUniforms(){uniform('uInvC','uniform1f',1/lightC());uniform('uEpochSeconds','uniform1f',unitsEpoch/lightC());}");
const geometryStart=h.indexOf('function elasticGeometry('),geometryEnd=h.indexOf('// One document/resource loader',geometryStart);
h=h.slice(0,geometryStart)+read('material-view/scene.js')+'\n'+h.slice(geometryEnd);
rep("['portal-scene-collection-1','portal-elastic-scenes-1'].includes(doc.version)","doc.version==='portal-scene-collection-1'");
rep("document:entry.asset&&!entry.scene.elasticResult?{...entry.scene,elasticResult:{asset:entry.asset}}:entry.scene","document:entry.scene");
rep("function sceneDocumentEntries(doc,name='场景'){","function sceneDocumentEntries(doc,name='场景'){\n if(doc.version==='portal-elastic-scenes-1')throw Error('请先用 material-view/migrate.py 转换场景集合');");
rep("const saved=scene.elasticResult,asset=saved.asset;","if(data.meta.schema==='portal-material-atlas-1')return rimLoadScene(scene,data);\n const saved=scene.elasticResult,asset=saved.asset;");
rep("async function elasticLoadAsset(file){","async function elasticLoadAsset(file){if(file?.name.endsWith('.material.json'))return rimLoadManifest(file);");
rep("await elasticLoadMicro(sceneAssets.get(file.name.replace('.psolid.gz','.bvh.gz')),data);return data;","await elasticLoadMicro(sceneAssets.get(file.name.replace('.psolid.gz','.bvh.gz')),data);if(!meta.physics)throw Error('结果缺少明确的度规与门运动记录，请先用 material-view/migrate.py 转换');return data;");
rep("function elasticRelease(){","function elasticRelease(){rimRelease();");
rep("for(const t of elasticState.dataset?.tileTextures||[])gl.deleteTexture(t);",'');
rep("for(const t of elasticState.textures)gl.deleteTexture(t);elasticState.textures=[];", "if(elasticState.dataset?.frameTexture)gl.deleteTexture(elasticState.dataset.frameTexture);releaseMaterialTiles();for(const t of elasticState.textures)gl.deleteTexture(t);elasticState.textures=[];");
rep("async function elasticApplyDisplay(saved){","async function elasticApplyDisplay(saved){if(elasticState.dataset?.meta.schema==='portal-material-atlas-1')return rimApplyDisplay(saved);");
rep("function elasticBind(){const d=elasticState.dataset;if(!d)return;","function elasticBind(){const d=elasticState.dataset;uniform('uRimEnabled','uniform1i',d?.meta.schema==='portal-material-atlas-1'?1:0);if(!d)return;if(d.meta.schema==='portal-material-atlas-1'){rimBind();return;}");
rep("uniform('uRimEnabled','uniform1i',d?.meta.schema==='portal-material-atlas-1'?1:0);if(!d)return;","uniform('uRimEnabled','uniform1i',d?.meta.schema==='portal-material-atlas-1'?1:0);if(!d||!materialPass)return;");
rep("if(!d||!materialPass)return;if(d.meta.schema", "if(!d||!materialPass)return;bindMaterialTiles();if(d.meta.schema");
rep("const m=d.meta,second=unitsEpoch/lightC()", "gl.activeTexture(gl.TEXTURE15);if(!d.frameTexture)d.frameTexture=materialFrames(d);gl.bindTexture(gl.TEXTURE_2D,d.frameTexture);uniform('uMaterialFrames','uniform1i',15);const m=d.meta,second=unitsEpoch/lightC()");
const bindGeom="geom=elasticGeometry(m),gamma=1/Math.sqrt(1-(geom.speed/lightC())**2),gm1=(geom.speed/lightC())**2*gamma*gamma/(gamma+1)";
rep(',phase=second-(m.start+base*m.dt),'+bindGeom,',phase=second-(m.start+base*m.dt)');
rep("uniform('uSolidTime','uniform4fv',[m.start,m.dt,phase,gm1]);","uniform('uSolidTime','uniform3fv',[m.start,m.dt,phase]);");
rep("uniform('uSolidWork','uniform4iv',[3,4,6,5]);","uniform('uSolidWork','uniform2iv',[3,4]);");
rep("uniform('uSolidWork','uniform2iv',[3,4]);","materialVertexWindow(d);uniform('uSolidWork','uniform2iv',[3,4]);");
rep("releaseMaterialTiles();for(const t", "if(elasticState.dataset?.worldVertices)gl.deleteTexture(elasticState.dataset.worldVertices.texture);releaseMaterialTiles();for(const t");
rep("uniform('uSolidWork','uniform4iv',[0,0,0,0]);","uniform('uSolidWork','uniform2iv',[0,0]);");
rep("d.tileKey='';",'');
// The CPU uses coarse bounds to build the uploaded time tree. Unit 8 now
// carries the world-event window. Keep the other dataset slots stable.
rep('solidTexture(a.bounds),solidTexture(data.baseTriangles','null,solidTexture(data.baseTriangles');
rep('gl.deleteTexture(elasticState.textures[3]);gl.deleteTexture(elasticState.textures[4]);elasticState.textures[3]=solidTexture(d.arrays.bounds);','gl.deleteTexture(elasticState.textures[4]);');
rep('const fresh=[solidTexture(combined),solidTexture(triangles,4,true),solidTexture(links,4,true)];for(let i=0;i<3;i++){gl.deleteTexture(elasticState.textures[i+3]);elasticState.textures[i+3]=fresh[i];}', 'const fresh=[solidTexture(triangles,4,true),solidTexture(links,4,true)];for(let i=0;i<2;i++){gl.deleteTexture(elasticState.textures[i+4]);elasticState.textures[i+4]=fresh[i];}');
rep("for(let i=0;i<9;i++){gl.activeTexture(gl.TEXTURE5+i);gl.bindTexture(gl.TEXTURE_2D,elasticState.textures[i]);}for(const [i,name] of ['uSolidQ','uSolidStress','uSolidMaterial','uSolidTree','uSolidTriangles','uSolidLinks','uSolidFine','uSolidPatch','uSolidError'].entries())uniform(name,'uniform1i',5+i);","for(const [i,name] of ['uSolidQ','uSolidStress','uSolidMaterial',null,'uSolidTriangles','uSolidLinks','uSolidFine','uSolidPatch','uSolidError'].entries()){if(!name)continue;gl.activeTexture(gl.TEXTURE5+i);gl.bindTexture(gl.TEXTURE_2D,elasticState.textures[i]);uniform(name,'uniform1i',5+i);}");
rep("'uSolidMaterial','uSolidTree','uSolidFine'","'uSolidMaterial','uSolidFine'");
rep("for(const name of ['uSolidQ','uSolidStress','uSolidMaterial','uSolidFine','uSolidError'])", "if(locations.uMaterialTiles){for(const name of ['uMaterialTiles','uMaterialFrames','uWorldNodes','uRimPlanes','uRimSlices','uRimGrid'])uniform(name,'uniform1i',5);}for(const name of ['uSolidQ','uSolidStress','uSolidMaterial','uSolidFine','uSolidError'])");
rep("uniform('uSolidGeometry','uniform4fv',[geom.radius,geom.exitX,geom.entryX,+(geom.motion==='roll')]);uniform('uSolidMotion','uniform2fv',[geom.speed,geom.omega]);","uniform('uMaterialPair','uniform1i',m.pair||0);");
h=replaceFunction(h,'elasticView',read('material-view/view.js'));
rep("function elasticLegend(){const m=elasticState.dataset?.meta;if(!m)return;","function elasticLegend(){const m=elasticState.dataset?.meta;if(!m)return;if(m.schema==='portal-material-atlas-1'){rimLegend();return;}");
rep("uniform('uCurveQuery','uniform1i',elasticState.dataset?1:0);","uniform('uCurveQuery','uniform1i',0);");
rep("function draw(view=null,explicit=false){","function draw(view=null,explicit=false){\n if(!rimReady())return;");
rep("function advanceSceneTime(dt,input={}){","function advanceSceneTime(dt,input={}){\n if(elasticState.dataset?.windows&&(!rimReady()||settings.timeScale>0&&!rimCanPlay(elasticState.dataset)))return;");
rep('const elapsed=Math.max(0,Math.min(dt,.08))*PortalStudioCore.timeScale(settings.timeScale);','let elapsed=Math.max(0,Math.min(dt,.08))*PortalStudioCore.timeScale(settings.timeScale);if(elasticState.dataset?.meta.schema===\'portal-material-atlas-1\'){const left=elasticState.dataset.meta.end-camera.coordinateTime/lightC();if(left<=0){changeTimeScale(0);return;}elapsed=Math.min(elapsed,left/Math.max(1,camera.U[0]));}');
rep('const meta=elasticState.dataset?.meta,dust=meta?.matter===\'dust\';','const meta=elasticState.dataset?.meta,dust=meta?.matter===\'dust\';$(\'elasticLOD\').disabled=false;$(\'elasticColor\').querySelector(\'[value="4"]\')?.remove();');
rep("$('elasticSection').disabled=!meta?.volumeN;","$('elasticSection').disabled=!meta?.volumeN;for(const id of ['elasticAxis','elasticSide','elasticCut','elasticOpacity'])$(id).disabled=!meta?.volumeN;");
rep("function unifiedSamplerDefaults(){","function unifiedSamplerDefaults(){\n uniform('uRimEnabled','uniform1i',0);");
rep("function unifiedGeometryKind(){return elasticState.dataset?'solid':geometry.proper?.thin?'thin':params.h>=params.a?'singular':'finite';}","function unifiedGeometryKind(){return geometry.proper?.thin?'thin':params.h>=params.a?'singular':'finite';}");
rep("function installElasticEditor(){",['frames','planes','slices','grid','runtime','stream','tiles','coverage'].map(name=>read('material-view/'+name+'.js')).join('\n')+'\nfunction installElasticEditor(){');
h=h.replace(/const VERSION='[^']+';/,"const VERSION='disc-portal-unified-3.13.0';");
// Keep the ordinary programs byte-identical, including the no-data register
// layout. Only the explicit material variant has the added query machinery.
const out=path.join(root,'portal_realtime_v3_3.html');
for(const id of ['fragmentShader','thinFragmentShader','singularFragmentShader']){
 const found=h.match(new RegExp('<script id="'+id+'"[^>]*>([\\s\\S]*?)</script>'))?.[1];
 if(found!==scripts.get(id))throw Error('Ordinary shader changed: '+id);
}
for(const name of ['elasticExpectedMouths','elasticGeometry','elasticRasterTarget','elasticDrawRaster','uElasticOrbit','uElasticGeometry','resolveSolidFragmentShader'])if(h.includes(name))throw Error('Retired path remains: '+name);
const js=[...h.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].filter(m=>!m[0].split('>')[0].includes('x-shader')).map(m=>m[1]);
js.forEach((s,i)=>new vm.Script(s,{filename:'script-'+i}));
fs.mkdirSync(path.join(here,'validation'),{recursive:true});
fs.writeFileSync(path.join(here,'validation','material.frag'),trace);
fs.writeFileSync(path.join(here,'validation','build.json'),JSON.stringify({output:out,ordinaryShadersUnchanged:true,retiredPathsAbsent:true,javascriptParsed:true,materialShaderBytes:trace.length},null,2));
return h;
};
if(require.main===module)require('../proper-portal/build.cjs');
