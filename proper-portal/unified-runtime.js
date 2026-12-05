// Fixed render stages, independent of c, motion or datasets.
// Compile once per context. Extensions select available stages at startup.
let unifiedStages=null,unifiedDummyTextures=null;
function ensureProperKind(kind){return ensureProperKindRaw(variantKind(kind));}
function unifiedGeometryKind(){return elasticState.dataset?'solid':geometry.proper?.thin?'thin':params.h>=params.a?'singular':'finite';}
function ensureProperProgram(){
 if(gl.isContextLost()||stopped)return false;
 if(!unifiedStages){
  unifiedStages=['finite','thin','singular','solid'];
  if(properTransferSupported())unifiedStages.push('mapFinite','resolve','resolveSolid');
  if(gl.getExtension('EXT_color_buffer_float'))unifiedStages.push('elasticRasterUnits','elasticDirectUnits');
  diagnostics.rendererPrograms=unifiedStages.slice();
 }
 const pending=[];
 for(const name of unifiedStages)if(!ensureProperKindRaw(name))pending.push(name);
 if(stopped||gl.isContextLost())return false;
 diagnostics.rendererPendingStages=pending;
 if(pending.length){
  const kind=pending[0],job=properCompiles[kind];properCompile=job;
  diagnostics.properCompiling=true;
  diagnostics.properCompileState={kind,phase:'await-completion',parallel:!!job.parallel,start:job.start};
  properCompileNotice(performance.now()-job.start>500);return false;
 }
 const entry=properPrograms[unifiedGeometryKind()];properProgram=entry.program;properLocations=entry.locations;
 program=properProgram;locations=properLocations;
 if(location.hash!=='#compile'&&!ensureProperWarmup(unifiedStages.filter(k=>!properPrograms[k]?.disabled)))return false;
 diagnostics.properCompiling=false;properCompileNotice(false);return true;
}
async function prepareProperRenderer(){
 while(!ensureProperProgram()){
  if(stopped||gl.isContextLost())throw Error('统一渲染器已停止');
  await new Promise(resolve=>setTimeout(resolve,30));
 }
}
function unifiedSamplerDefaults(){
 uniform('uElasticEnabled','uniform1i',elasticState.dataset?1:0);
 // WebGL validates sampler types even in a disabled uniform branch. Bind
 // complete placeholders so unloaded elastic/transfer inputs remain valid.
 if(!unifiedDummyTextures){
  unifiedDummyTextures=[];
  for(const [unit,target,internal,format,type,data] of [
   [5,gl.TEXTURE_2D,gl.RGBA32F,gl.RGBA,gl.FLOAT,new Float32Array(4)],
   [9,gl.TEXTURE_2D,gl.RGBA32I,gl.RGBA_INTEGER,gl.INT,new Int32Array(4)],
   [14,gl.TEXTURE_2D_ARRAY,gl.RGBA32F,gl.RGBA,gl.FLOAT,new Float32Array(4)]]){
   const texture=gl.createTexture();gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(target,texture);
   if(target===gl.TEXTURE_2D_ARRAY)gl.texImage3D(target,0,internal,1,1,1,0,format,type,data);else gl.texImage2D(target,0,internal,1,1,0,format,type,data);
   gl.texParameteri(target,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(target,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
   unifiedDummyTextures.push({unit,target,texture});
  }
 }
 for(const {unit,target,texture} of unifiedDummyTextures){gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(target,texture);}
 for(const name of ['uSolidQ','uSolidStress','uSolidMaterial','uSolidTree','uSolidFine','uSolidError'])uniform(name,'uniform1i',5);
 for(const name of ['uSolidPatch','uSolidTileHeads','uSolidTileIDs','uSolidTriangles','uSolidLinks','uSolidRasterRecords'])uniform(name,'uniform1i',9);
 for(const name of ['uSolidHits','uTransferX','uTransferK','uTransferMeta','uTransferSolid'])uniform(name,'uniform1i',14);
 if(!elasticState.dataset){uniform('uSolidSize','uniform4iv',[0,0,0,0]);uniform('uSolidFineSize','uniform3iv',[0,0,0]);uniform('uSolidWork','uniform4iv',[0,0,0,0]);uniform('uSolidTileSize','uniform4iv',[1,1,8,0]);}
 gl.activeTexture(gl.TEXTURE0);
}
