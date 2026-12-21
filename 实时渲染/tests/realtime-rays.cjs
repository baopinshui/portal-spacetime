// End-to-end Vulkan outgoing rays, checked against the independent CPU
// connection integrator. Test runtime reads a finer CPU step configuration.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const file=path.resolve(process.argv[2]||'portal_realtime_v3_3.html'),tag=process.argv[3]||'current';
const I=[[1,0,0],[0,1,0],[0,0,1]],cases=[];
for(const kind of ['spin','acceleration','general'])for(const chart of [0,1,2,3])for(const mix of [0,1]){
 const keys=kind==='spin'?[{tau:0},{tau:4,omega:[0,.16,0]},{tau:44,omega:[0,.16,0]},{tau:48}]:kind==='acceleration'?[{tau:0},{tau:3,a:[0,0,.025]},{tau:6},{tau:9,a:[0,0,-.025]},{tau:12},{tau:15,a:[0,0,-.025]},{tau:18},{tau:21,a:[0,0,.025]},{tau:24}]:[{tau:0},{tau:3,a:[.02,-.01,.025],omega:[.06,.1,-.02]},{tau:7,a:[-.015,.025,-.02],omega:[-.02,.07,.06]},{tau:10}];
 cases.push({name:`${kind}-${chart}-${mix}`,scene:{params:{R:2,a:.3,h:2*.3/Math.PI},mouths:[{center:[-7,0,0],basis:I,clock:0},{center:[7,0,0],basis:I,clock:0,motion:{keys}}],objects:[],settings:{step:.1,budget:1024,lightSpeed:1,transferEnabled:false,dynamicScale:1,rayMix:mix,fov:55},camera:{mode:'static',state:{chart,pair:0,q:chart===3?[0,.3,.2]:chart===0?[7,.1,5]:[.15,.1,0]},forward:chart===3?[1,.1,.1]:chart===0?[0,0,-1]:[.05,.03,1],up:[0,1,0],coordinateTime:kind==='general'?5:chart===0?12:8,properTime:0}},mix});
}
(async()=>{const b=await chromium.launchPersistentContext(path.resolve('tests/artifacts/unified-vulkan-profile'),{channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});try{
 const page=await b.newPage();await page.setViewportSize({width:9,height:9});
 await page.addInitScript(()=>{const source=WebGL2RenderingContext.prototype.shaderSource;WebGL2RenderingContext.prototype.shaderSource=function(shader,s){
  // The CPU reference propagates geodesics without material occlusion. Even
  // objects:[] creates mouth labels, which must not terminate this GPU probe.
  s=s.replace('float scene4(int chart,vec3 ro,vec3 rd,float rayTime,float rayDT){','float scene4(int chart,vec3 ro,vec3 rd,float rayTime,float rayDT){return FAR;');return source.call(this,shader,s);
 };const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await page.goto(pathToFileURL(file).href);await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:300000,polling:100});
 const render=await page.evaluate(()=>portalDebug.getState().render);assert(render.ready,JSON.stringify(render));assert(/Vulkan/.test(render.renderer));
 const context=vm.createContext({console,Blob,TextEncoder}),original=fs.readFileSync('proper-portal/original-v3-before-proper.html','utf8');
 for(const m of [...original.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],context);
 for(const name of ['core','geometry','thin','thin-critical','thin-rim']){let s=fs.readFileSync(`proper-portal/${name}.js`,'utf8');if(name==='geometry')s=s.replaceAll('.035/','.007/').replaceAll('.045*','.009*').replaceAll('.045/','.009/');vm.runInContext(s,context);}
 const report={file,tag,rows:[]};
 const selected=process.env.THIN_RAYS?cases.filter(s=>s.name.startsWith('spin-')).flatMap(s=>[.019,.006,.002].map(h=>({...structuredClone(s),name:s.name+'-h'+h,scene:{...structuredClone(s.scene),params:{R:2,a:h*Math.PI/2,h}}}))):cases;
 if(process.env.THIN_RAYS==='dual')for(const s of selected){s.name='dual-'+s.name;for(let i=0;i<2;i++){const omega=i?[0,0,.16]:[0,.16,0];s.scene.mouths[i].motion={mode:'loop',keys:[{tau:0,omega},{tau:2*Math.PI/.16,omega}]};}}
 if(process.env.THIN_RAYS==='inertial')for(const s of selected){s.name='inertial-'+s.name;s.scene.params.a=.3;for(const m of s.scene.mouths)delete m.motion;}
 for(const spec of selected){
  if(process.env.RAY_CASE&&!spec.name.includes(process.env.RAY_CASE))continue;
  const probes=await page.evaluate(spec=>{const d=portalDebug;d.setScene(spec.scene);d.setPaused(true);d.renderOnce();const gl=d.gl;gl.getExtension('EXT_color_buffer_float');const t=gl.createTexture(),f=gl.createFramebuffer();gl.activeTexture(gl.TEXTURE15);gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,9,9,0,gl.RGBA,gl.FLOAT,null);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);
   const output={};for(const debug of [5,7]){d.setSettings({debug,rayMix:spec.mix});d.renderOnce();const a=new Float32Array(9*9*4);gl.readPixels(0,0,9,9,gl.RGBA,gl.FLOAT,a);output[debug]=a;}
   const rows=[],tan=Math.tan(spec.scene.settings.fov*Math.PI/360);for(const y of [0,2,4,6,8])for(const x of [0,2,4,6,8]){const at=(y*9+x)*4,local=[(2*(x+.5)-9)/9*tan,(2*(y+.5)-9)/9*tan,1],k=d.camera.ray(local,spec.mix===1).k;rows.push({x,y,k,gpu:Array.from(output[7].slice(at,at+4)),status:output[5][at]});}
   gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(f);gl.deleteTexture(t);return {rows,camera:d.getState().camera,glError:gl.getError()};
  },spec);
  const g=new context.PortalGeometry({...spec.scene.params,mouths:JSON.parse(JSON.stringify(spec.scene.mouths))});context.ProperPortal.setup(g);const rows=[];
  // Continue far enough to include a second mouth after exiting an initial
  // interior chart. Six units truncated exactly those valid re-entry rays.
  for(const r of probes.rows){const cpu=g.advance4(spec.scene.camera.state,spec.scene.camera.coordinateTime,r.k,60);rows.push({...r,cpu:cpu.k,cpuOK:cpu.ok,cpuChart:cpu.state.chart,transitions:cpu.transitions,error:Math.hypot(...r.gpu.map((x,i)=>x-cpu.k[i]))});}
  const summary={name:spec.name,glError:probes.glError,maxError:Math.max(...rows.map(r=>r.error)),failed:rows.filter(r=>r.status!==0||!r.cpuOK||r.cpuChart!==0).length,rows};report.rows.push(summary);fs.writeFileSync(`tests/artifacts/realtime-rays-${tag}.json`,JSON.stringify(report,null,2));console.log(JSON.stringify({...summary,rows:undefined}));
 }
 assert(report.rows.every(r=>r.glError===0&&r.failed===0));assert(report.rows.every(r=>r.maxError<.0005));
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
