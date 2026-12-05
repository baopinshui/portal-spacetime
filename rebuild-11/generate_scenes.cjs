const fs=require('fs'),path=require('path'),vm=require('vm'),zlib=require('zlib'),assert=require('assert');
const root=path.resolve(__dirname,'..'),folder=path.join(root,'examples/extended-results');
const ctx=vm.createContext({});vm.runInContext(fs.readFileSync(path.join(root,'elastic-view/result-geometry.js'),'utf8'),ctx);
const base=JSON.parse(fs.readFileSync(path.join(__dirname,'recipes/examples/elastic-results/rel_center.scene.json'),'utf8'));
const labels={rel_center:'相对论弹性体 · 翻转正中 · 48³',soft_center:'SI 软材料 · 翻转正中 · 48³',hard_center:'SI 硬材料 · 翻转正中 · p16',rel_roll:'相对论弹性体 · 滚转 · 48³',si_soft_roll:'SI 软材料 · 滚转 · 48³',si_hard_roll:'SI 硬材料 · 滚转 · p16',rel_flip_edge_far:'相对论弹性体 · 门沿转轴 · 偏移 +1 m · 48³',dust_rel_flip:'尘埃立方体 · 翻转正中 · c = 1',dust_si_flip:'尘埃立方体 · 翻转正中 · SI',dust_rel_roll:'尘埃立方体 · 滚转 · c = 1',dust_si_roll:'尘埃立方体 · 滚转 · SI'};
function header(file){return new Promise((resolve,reject)=>{const input=fs.createReadStream(file),gz=zlib.createGunzip();let chunks=[],length=0,done=false;const fail=e=>{if(!done){done=true;reject(e)}input.destroy();gz.destroy()};input.on('error',fail);gz.on('error',fail);gz.on('data',b=>{chunks.push(b);length+=b.length;if(length<12)return;const all=Buffer.concat(chunks),need=12+all.readUInt32LE(8);if(length>=need){done=true;input.destroy();gz.destroy();try{resolve(JSON.parse(all.subarray(12,need)))}catch(e){reject(e)}}});gz.on('end',()=>{if(!done)fail(Error('Incomplete asset header'))});input.pipe(gz)})}
(async()=>{
 const scenes=[],report=[];
 for(const [name,label] of Object.entries(labels)){
  const asset=name+'.psolid.gz',m=JSON.parse(fs.readFileSync(path.join(folder,name+'.metadata.json'),'utf8')),embedded=await header(path.join(folder,asset));
  for(const meta of [m,embedded]){assert.equal(meta.metric,'common-motion-flat',name);assert(Math.abs(meta.h-2*meta.a/Math.PI)<1e-13,name);assert(meta.frames>1&&meta.vertices>0,name)}
  for(const key of ['c','a','h','frames','vertices','dt'])assert.equal(m[key],embedded[key],name+' '+key);
  const source=fs.realpathSync.native(path.resolve(root,m.source));assert(source.startsWith('E:\\传送门计算结果\\'),source);
  const scene=structuredClone(base),g=m.geometry,C=m.c;scene.params={R:m.R??2,a:m.a,h:m.h};scene.metric='common-motion-flat';
  scene.settings={...scene.settings,lightSpeed:C,transferEnabled:false,fov:65,dynamicScale:1};scene.mouths=ctx.elasticExpectedMouths(m);
  const target=[g.entryX+(m.offset||0),0,0],pos=target.map((x,j)=>x+[.4,1.25,g.motion==='roll'?3.5:-3.5][j]),seconds=C===1?1.5:-1;
  scene.camera={mode:'static',state:{chart:0,q:pos},forward:target.map((x,j)=>x-pos[j]),up:[0,1,0],speed:2.4,acceleration:.7,coordinateTime:seconds*C,properTime:seconds*C};
  scene.elasticResult={asset,color:m.matter==='dust'?3:0,lod:true,section:false,axis:1,side:1,cut:0,opacity:.2};
  ctx.elasticValidateScene(scene,embedded);assert(fs.statSync(path.join(folder,name+'.lod.gz')).size>0);
  scenes.push({name:label,asset,scene});report.push({id:name,source,asset,frames:m.frames,vertices:m.vertices,metric:m.metric,h:m.h,validated:true});
 }
 const removed=[];
 for(const dir of [folder,path.join(root,'examples/elastic-results')])for(const name of fs.readdirSync(dir))if(name.endsWith('.scene.json')||name.endsWith('.scenes.json')){
  const target=path.resolve(dir,name);assert(path.dirname(target)===path.resolve(dir));fs.unlinkSync(target);removed.push(target);
 }
 for(const item of scenes)fs.writeFileSync(path.join(folder,item.asset.replace('.psolid.gz','.scene.json')),JSON.stringify(item.scene,null,2));
 fs.writeFileSync(path.join(folder,'extended.scenes.json'),JSON.stringify({version:'portal-scene-collection-1',description:'新度规的十一组高精度结果；a=0.3，h=0.6/π；光路复用关闭。',scenes},null,2));
 fs.writeFileSync(path.join(folder,'README.txt'),'新度规 · 十一组高精度场景\n\n在 portal_realtime_v3_3.html 中点击“载入场景文件夹”，选择本文件夹。\nextended.scenes.json 包含全部11组；也可载入单个 .scene.json，并选择同名 .psolid.gz 和 .lod.gz。\nJSON与渲染资源应放在同一文件夹；原始HDF5位于 E:\\传送门计算结果\\rebuild-11\\highres。\n新度规：a=0.3，h=0.6/pi。使用已经完成的高精度数据，未重新计算或降低精度。\n场景共用原有时间控制，光路复用默认关闭。尘埃颜色表示标签映射应变；没有弹性应力。\n');
 const obsolete=path.join(folder,'旧结果已删除.txt');if(fs.existsSync(obsolete))fs.unlinkSync(obsolete);
 fs.writeFileSync(path.join(root,'examples/elastic-results/README.txt'),'原三组场景已合并到 ..\\extended-results。请载入该文件夹的 extended.scenes.json，选择新度规的11组结果。\n');
 fs.writeFileSync(path.join(__dirname,'scene-generation.json'),JSON.stringify({scenes:report,removedOldScenes:removed},null,2));
 console.log('Created and validated 11 scenes; removed '+removed.length+' old scene files.');
})().catch(e=>{console.error(e);process.exitCode=1});
