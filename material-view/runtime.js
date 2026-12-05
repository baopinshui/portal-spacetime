async function rimLoadManifest(file){
 const meta=JSON.parse(await file.text());
 if(meta.schema!=='portal-material-atlas-1'||meta.physics?.metric!=='portal-symmetric-new')throw Error('未知材料度规或显示格式');
 if(meta.c!==299792458||meta.physics.mouths.some(m=>m.motion||Math.hypot(...m.velocity)>0))throw Error('该分段显示包要求静止门与 SI 光速');
 if(!Array.isArray(meta.packets)||!meta.packets.length||meta.samples.length!==meta.packets.length+1)throw Error('材料时间索引不完整');
 for(let i=0;i<meta.samples.length;i++)if(!Number.isFinite(meta.samples[i])||(i&&meta.samples[i]<=meta.samples[i-1]))throw Error('材料时刻必须严格递增');
 const missing=meta.packets.filter(p=>!sceneAsset(p.file));if(missing.length)throw Error('缺少 '+missing.length+' 个显示数据文件，请选择完整场景文件夹');
 return {meta,windows:new Map(),workers:[],roots:[],nodes:0,loadedKey:null};
}
async function rimPacket(compressed,expected){
 if(crypto.subtle){const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',compressed))).map(x=>x.toString(16).padStart(2,'0')).join('');if(digest!==expected.sha256)throw Error('显示文件校验失败：'+expected.file);}
 const raw=await new Response(new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(),bytes=new Uint8Array(raw),view=new DataView(raw);
 if(new TextDecoder().decode(bytes.subarray(0,8))!=='PMATLAS1')throw Error('未知显示分段');
 const n=view.getUint32(8,true);if(12+n>raw.byteLength)throw Error('损坏的显示文件头');
 const meta=JSON.parse(new TextDecoder().decode(bytes.subarray(12,12+n))),arrays={};
 for(const [key,a] of Object.entries(meta.arrays)){
  const at=12+n+a.offset;if(at%4||a.bytes%4||at+a.bytes>raw.byteLength)throw Error('显示数组越界');
  arrays[key]=a.dtype==='int32'?new Int32Array(raw,at,a.bytes/4):new Float32Array(raw,at,a.bytes/4);
 }
 if(meta.start!==expected.start||meta.end!==expected.end||meta.prisms!==expected.prisms||arrays.position.length!==meta.prisms*24||arrays.tree.length%12)throw Error('显示索引与分段不一致');
 return {meta,arrays};
}
function rimWanted(d){
 const m=d.meta,T=camera.coordinateTime/lightC(),eye=camera.state.q;
 const extent=Math.max(...m.worldBounds.flat().map(Math.abs),...geometry.mouths.flatMap(p=>p.center.map(Math.abs)),params.R+params.a)+1;
 // Static metric: |dt/dl|<=1/c for the renderer's optical/spatial blend.
 // Each outer segment lies between finite scene bounds. This deliberately
 // overestimates every budget-limited throat traversal and external hop.
 const mappedExtent=extent+(d.placement?2*Math.max(...d.placement.flatMap(m=>m.center.map(Math.abs))):0);
 const distance=(camera.state.chart===0?Math.hypot(...eye):mappedExtent)+4*mappedExtent+settings.budget*(128*(params.R+params.a)+8*mappedExtent);
 const start=T-distance/lightC(),end=T+1e-7,ids=[];
 for(let i=0;i<m.packets.length;i++){const p=m.packets[i];if(p.end>=start&&p.start<=end)ids.push(i);}
 // The first sample has no invented past; the last sample has no invented
 // future. Outside this interval the shader returns no recorded material.
 if(ids.length>16)throw Error('当前视角要求同时读取过多历史分段；请靠近场景或降低光线步数上限');
 return ids;
}
async function rimLoadScene(scene,d){
 elasticCheckScene(scene,d.meta.c,d.meta);
 const flips=rimPlacement(scene,d.meta);d.placement=flips?.map((sign,i)=>({sign,center:d.meta.physics.mouths[i].center}));
 unitsLoading=true;try{setScene(scene);}finally{unitsLoading=false;}
 elasticState.dataset=d;elasticState.asset=scene.elasticResult.asset;
 rimApplyDisplay(scene.elasticResult);syncUnitsUI();
 try{await rimPrime(d);if(elasticState.dataset===d)await prepareProperRenderer();}
 catch(e){if(elasticState.dataset===d)elasticRelease();throw e;}
}
function rimApplyDisplay(saved){
 Object.assign(elasticState,{color:saved.color??0,section:false,lod:false,axis:0,side:1,cut:0,opacity:1});
 $('elasticColor').querySelector('[value="1"]').disabled=false;
 $('elasticSection').checked=false;$('elasticSection').disabled=true;$('elasticLOD').checked=false;$('elasticLOD').disabled=true;
 for(const id of ['elasticAxis','elasticSide','elasticCut','elasticOpacity'])$(id).disabled=true;
 if(!$('elasticColor').querySelector('[value="4"]')){const o=document.createElement('option');o.value='4';o.textContent='损伤 / 断裂';$('elasticColor').append(o);}
 $('elasticColor').value=elasticState.color;
 rimLegend();
}
function rimLegend(){const m=elasticState.dataset.meta;$('elasticLegend').textContent=elasticState.color===4?'损伤 D：0—1；断面来自仍承载的四面体边界':elasticState.color===1?'Kirchhoff von Mises 应力 / Pa：0—'+m.maxStress.toExponential(3):elasticState.color===2?'最大伸长比 − 1：0—'+m.maxStrain.toExponential(3):'材料坐标纹理；橙色为离散碎片';}
function rimBind(){
 const d=elasticState.dataset,m=d.meta;
 const names=['uSolidQ','uSolidStress','uSolidMaterial','uSolidError','uSolidFine','uRimPlanes','uRimSlices','uRimGrid'];
 const units=[5,6,7,8,10,11,13,12];for(let i=0;i<elasticState.textures.length;i++){gl.activeTexture(gl.TEXTURE0+units[i]);gl.bindTexture(gl.TEXTURE_2D,elasticState.textures[i]);uniform(names[i],'uniform1i',units[i]);}
 uniform('uRimRootOffset','uniform1i',d.rootOffset);uniform('uRimBins','uniform1i',d.sliceBins);
 uniform('uRimEnabled','uniform1i',1);uniform('uRimNodes','uniform1i',d.nodes);uniform('uRimRootCount','uniform1i',d.roots.length);
 const roots=new Int32Array(80);roots.fill(-1);roots.set(d.roots);uniform('uRimRoots[0]','uniform1iv',roots);
 uniform('uRimTime','uniform3fv',[camera.coordinateTime/lightC(),m.start,m.end]);uniform('uSolidColor','uniform1i',elasticState.color);uniform('uSolidRange','uniform2fv',[m.maxStress,m.maxStrain]);
 gl.activeTexture(gl.TEXTURE0);
}
