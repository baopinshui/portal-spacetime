// Exercise the actual host render sequence, cache invalidation and GL state.
const assert=require('assert'),fs=require('fs'),path=require('path'),{c,D}=require('./units-elastic.cjs');
const scene=JSON.parse(fs.readFileSync(path.join(__dirname,'../examples/elastic-results/rel.scenes.json'))).scenes[1].scene;
c.hostEval(`{
 const d={meta:{fineBlocks:1,blocks:1,fineBlockFrames:6,blockFrames:6,triangles:32,patches:1}},coarse=new Float32Array(36),fine=new Float32Array(24);
 for(let ch=0;ch<3;ch++){coarse.set([-1,32,1,0],ch*12+8);fine.set([0,0,5,0,1,1,6,1],ch*8);}
 const tree=elasticFineTree(d,coarse,fine,1,1);if(!(tree[16]>tree[20]&&tree[18]===5&&tree[22]===6))throw Error('Culling must retain intrinsic depth for the moving-chart clock');
}`);
D.setScene(scene);let next=1,current=0,framebuffer=null,viewport=[0,0,640,480],draws=[],uploads=0,unit=0;const enabled=new Set(),constants={TEXTURE0:33984,TEXTURE5:33989,TEXTURE14:33998,TEXTURE15:33999,MAX_TEXTURE_SIZE:3379,NO_ERROR:0,FRAMEBUFFER_COMPLETE:36053,FRAMEBUFFER_BINDING:36006,VIEWPORT:2978};
constants.SCISSOR_BOX=3088;let scissorBox=[0,0,640,480];
const api={...constants,getParameter:k=>k===3379?16384:k===36006?framebuffer:k===2978?viewport:k===3088?scissorBox:null,getError:()=>0,getExtension:()=>null,checkFramebufferStatus:()=>36053,createTexture:()=>next++,createFramebuffer:()=>next++,createRenderbuffer:()=>next++,createBuffer:()=>next++,isEnabled:k=>enabled.has(k),enable:k=>enabled.add(k),disable:k=>enabled.delete(k),useProgram:p=>current=p,bindFramebuffer:(t,f)=>framebuffer=f,viewport:(...v)=>viewport=v,scissor:(...v)=>scissorBox=v,drawArrays:(...args)=>draws.push([current,...args]),drawArraysInstanced:(...args)=>draws.push([current,...args]),texImage2D:()=>uploads++};
api.activeTexture=x=>unit=x-33984;api.texImage2D=()=>{if(unit===15)uploads++;};
let enumValue=50000;const fake=new Proxy(api,{get:(t,k)=>k in t?t[k]:/^[A-Z_0-9]+$/.test(k)?t[k]=enumValue++:()=>{}});c.rasterGL=fake;
c.hostEval(`gl=rasterGL;canvas.width=640;canvas.height=480;settings.debug=0;settings.transferEnabled=false;
 camera.U=[1,0,0,0];unitsPrepareFrame();
 elasticState.dataset={meta:{c:1,vertices:1,frames:2,nodes:1,blocks:1,triangles:32,fineBlocks:1,fineBlockFrames:6,start:0,dt:1},timeTree:new Float32Array(36),timeNodes:1};
 for(let ch=0;ch<3;ch++)elasticState.dataset.timeTree.set([1e10,1e10,1e10,0,1e10+1,1e10+1,1e10+1,1,-1,32,1,0],ch*12);
 elasticState.textures=Array(9).fill(null);
 const testLocations=new Proxy({},{get:(t,k)=>k==='uSolidTileHeads'?undefined:k});
 properPrograms.elasticRasterUnits={program:101,locations:testLocations};properPrograms.elasticDirectUnits={program:102,locations:testLocations};properProgram=103;properLocations=testLocations;`);
function draw(){draws=[];assert(c.hostEval('elasticDrawRaster(null)'));assert.equal(framebuffer,null);assert.deepEqual(viewport,[0,0,640,480]);assert.deepEqual(scissorBox,[0,0,640,480]);return draws.map(x=>x[0]).filter((x,i,a)=>i===0||x!==a[i-1]);}
assert.deepEqual(draw(),[102,103]);
assert.deepEqual(draw(),[102,103],'unchanged event reuses exact hit images');
c.hostEval('elasticState.color=2;elasticState.opacity=.7;');assert.deepEqual(draw(),[102,103],'material changes do not rebuild intersections');
const before=uploads;c.hostEval('unitsEpoch+=.01;');assert.deepEqual(draw(),[102,103]);assert.equal(uploads,before,'same time window retains instance texture');
c.hostEval('settings.fov+=1');assert.deepEqual(draw(),[102,103]);
draws=[];c.hostEval('elasticRasterInstances(7000)');assert.deepEqual(draws.map(x=>x.at(-1)),[3072,3072,856]);
draws=[];c.hostEval('properSubmitWarmup("elasticRasterUnits")');assert.deepEqual(draws.map(x=>x[0]),[101]);
c.hostEval('camera.U=[Math.cosh(.2),0,0,Math.sinh(.2)]');assert.equal(c.hostEval('elasticDrawRaster(null)'),false,'boosted view takes the complete reference path');
// ANGLE may report LINK_STATUS=true while its native fragment variant failed.
api.getShaderParameter=()=>true;api.getProgramParameter=()=>true;
api.getProgramInfoLog=()=>"internal error: invalid access of unbound variable\nWarning: D3D shader compilation failed with skip optimization flags. (ps_5_0)";
c.hostEval(`properCompiles.elasticBadUnits={p:91,vs:92,fs:93,parallel:null,start:performance.now()};diagnostics.properCompileState={kind:'elasticBadUnits'};`);
assert(c.hostEval('ensureProperKindRaw("elasticBadUnits")'));
assert(c.hostEval('properPrograms.elasticBadUnits.disabled'));
assert(c.hostEval('diagnostics.elasticBadUnitsNativeCompilerErrors.length')===2);
c.hostEval('elasticRelease()');assert.equal(c.hostEval('elasticRasterTarget'),null);
console.log('PASS raster/direct/fallback host sequence / event and pose invalidation / shading-only reuse / exact-hit refresh / boosted fallback / resource release');
