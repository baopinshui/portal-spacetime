const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict');
const {Worker:NodeWorker}=require('node:worker_threads');
const dir=path.join(__dirname,'validation/synthetic/display');
const files=new Map(fs.readdirSync(dir).map(name=>[name,new File([fs.readFileSync(path.join(dir,name))],name)]));
const blobs=new Map(),uploads=[],deleted=new Set(),uniforms={};let bound,workers=0;
class BrowserWorker{
 constructor(url){
  workers++;
  this.ready=blobs.get(url).text().then(source=>{
   const worker=new NodeWorker("const {parentPort}=require('node:worker_threads');global.postMessage=(v,t)=>parentPort.postMessage(v,t);"+source+";parentPort.on('message',data=>onmessage({data}));",{eval:true});
   worker.on('message',data=>this.onmessage({data}));worker.on('error',error=>this.onerror(error));return worker;
  });
 }
 postMessage(v,t){this.ready.then(w=>w.postMessage(v,t));}
 terminate(){this.ready.then(w=>w.terminate());}
}
const gl={getParameter:()=>256,activeTexture(){},texParameteri(){},getError:()=>0,NO_ERROR:0,createTexture(){const t={};uploads.push(t);return t;},bindTexture(k,t){bound=t;},
 texStorage2D(k,l,f,w,h){bound.width=w;bound.data=new Float32Array(4*w*h);},
 texSubImage2D(k,l,x,y,w,h,f,type,a,at){bound.data.set(a.subarray(at,at+4*w*h),4*(x+y*bound.width));},
 deleteTexture(t){assert(!deleted.has(t),'double disposal');deleted.add(t);}};
const ctx=vm.createContext({console,performance,setTimeout,clearTimeout,Math,JSON,Map,Set,Float32Array,Int32Array,Uint8Array,DataView,TextDecoder,Response,Blob,DecompressionStream,crypto:require('crypto').webcrypto,Worker:BrowserWorker,navigator:{hardwareConcurrency:4},URL:{createObjectURL:b=>{blobs.set('blob',b);return 'blob';},revokeObjectURL:u=>blobs.delete(u)},gl,
 sceneAsset:name=>files.get(name),elasticState:{dataset:null,textures:[]},uniform:(k,t,v)=>uniforms[k]=v,elasticStatus(){},diagnostics:{},
 camera:{coordinateTime:.15*299792458,state:{chart:0,q:[-9,1,2]},U:[1,0,0,0],_restDirections:()=>[[1,0,0],[0,1,0],[0,0,1]]},canvas:{width:192,height:128},lightC:()=>299792458,params:{R:2,a:.09},settings:{budget:512,fov:65},geometry:{mouths:[]},PortalStudioCore:{rayVisual:()=>({blend:0})},changeTimeScale(){}});
for(const name of ['planes','slices','grid','runtime','tiles','stream'])vm.runInContext(fs.readFileSync(path.join(__dirname,name+'.js'),'utf8'),ctx);
const call=code=>vm.runInContext(code,ctx),sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
(async()=>{
 ctx.manifest=files.get('result.material.json');const d=ctx.d=await call('rimLoadManifest(manifest)');ctx.elasticState.dataset=d;
 await call('rimPrime(d)');assert.equal(workers,1);const firstCount=uploads.length;assert(firstCount>8);assert.equal(ctx.elasticState.textures.length,8);
 assert(call("materialTileLists(d,null)"));assert.equal(uploads.length,firstCount);
 assert.deepEqual(Array.from(d.loadedIDs),[1]);assert.equal(d.rootOffset,5);assert.equal(d.roots.length,5);
 const chunks=await Promise.all(d.meta.packets.map(async packet=>{ctx.fileData=await files.get(packet.file).arrayBuffer();ctx.packetMeta=packet;return call('rimPacket(fileData,packetMeta)');}));
 let nodes=0,prisms=0;
 for(const {meta,arrays} of chunks){
  for(let i=0;i<arrays.tree.length;i+=12){assert.equal(d.tileTree[12*nodes+i+10],arrays.tree[i+10]+nodes);if(arrays.tree[i+9]>0)assert.equal(d.tileTree[12*nodes+i+8],arrays.tree[i+8]+prisms);}
  const values=uploads[0].data.subarray(24*prisms,24*prisms+arrays.position.length);
  assert.deepEqual(Array.from(values),Array.from(arrays.position));prisms+=meta.prisms;nodes+=arrays.tree.length/12;
 }
 assert.equal(d.prisms,prisms);ctx.camera.coordinateTime=.1*299792458;assert(call('rimReady()'));assert.deepEqual(Array.from(d.loadedIDs),[0,1]);assert.equal(uploads.length,firstCount);
 call('rimBind()');const samplers=['uSolidQ','uSolidStress','uSolidMaterial','uSolidError','uSolidFine','uRimPlanes','uRimSlices','uRimGrid'];assert.deepEqual(samplers.map(k=>uniforms[k]),[5,6,7,8,10,11,13,12]);assert.equal(uniforms.uRimRootOffset,0);
 ctx.packetMeta={...d.meta.packets.at(-1),sha256:'bad'};ctx.fileData=await files.get(ctx.packetMeta.file).arrayBuffer();
 await assert.rejects(call('rimPacket(fileData,packetMeta)'),/校验失败/);
 ctx.camera.coordinateTime=2*299792458;assert.equal(call('rimReady()'),false);
 while(!call('rimReady()'))await sleep(1);assert.equal(d.roots.length,0);assert.equal(deleted.size,firstCount);
 ctx.camera.coordinateTime=.2*299792458;assert.equal(call('rimReady()'),false);
 while(!call('rimReady()'))await sleep(1);assert.deepEqual(Array.from(d.loadedIDs),[1,2]);assert.equal(d.windows.size,1);assert(call('rimCanPlay(d)'));
 // Release while the next seek is pending. The retained active textures are
 // owned by the normal elasticRelease path, including its single final delete.
 ctx.camera.coordinateTime=3*299792458;call('rimReady();rimRelease()');
 for(const t of ctx.elasticState.textures)gl.deleteTexture(t);
 await sleep(30);assert.equal(deleted.size,uploads.length);assert.equal(d.windows.size,0);
 const second=ctx.d=await call('rimLoadManifest(manifest)');ctx.elasticState.dataset=second;second.groups=[[0,1],[1,2],[2,3]];
 ctx.camera.coordinateTime=.05*299792458;await call('rimPrime(d)');await Promise.all(second.plan.map(w=>w.done));
 const warmed=uploads.length,firstTree=second.tileTree;ctx.camera.coordinateTime=.1*299792458;
 assert(call('rimReady()'));assert.notEqual(second.tileTree,firstTree);assert.deepEqual(Array.from(second.loadedIDs),[0,1]);
 ctx.camera.coordinateTime=.21*299792458;assert(call('rimReady()'));assert.equal(second.rootOffset,5);assert(call('materialTileLists(d,null)'));assert.equal(uploads.length,warmed);
 call('rimRelease();releaseMaterialTiles()');for(const t of ctx.elasticState.textures)gl.deleteTexture(t);
 assert.equal(deleted.size,uploads.length);
 const report={preuploadedScreenTiles:true,overlappingGPUWindows:true,backgroundDecode:true,preloadedBoundary:true,mergedOffsets:true,textureRows:true,activeRootOffset:true,seekAndRetire:true,checksumVerified:true,releaseDuringSeek:true};
 fs.writeFileSync(path.join(__dirname,'validation/packet-tests.json'),JSON.stringify(report,null,2));console.log(report);
})().catch(e=>{console.error(e);process.exit(1);});

