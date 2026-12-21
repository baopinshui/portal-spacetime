// End-to-end Vulkan outgoing rays, checked against the independent CPU
// connection integrator. Test runtime reads a finer CPU step configuration.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const file=path.resolve(process.argv[2]||'portal_realtime_v3_3.html'),tag=process.argv[3]||'degenerate';
const I=[[1,0,0],[0,1,0],[0,0,1]],cases=[];
for(const params of [{R:2,a:0,h:.4},{R:2,a:.3,h:0}])for(const side of [-1,1])for(const offset of [0,1.8,2.1]){
 cases.push({name:`a${params.a}-h${params.h}-side${side}-x${offset}`,scene:{params,mouths:[{center:[-7,0,0],basis:I,gluing:{handedness:'flip'}},{center:[7,0,0],basis:I}],objects:[],settings:{step:.055,budget:2048,lightSpeed:1,transferEnabled:false,dynamicScale:1,rayMix:0,fov:45},camera:{mode:'static',state:{chart:0,q:[-7+offset,0,side*3]},forward:[0,0,-side],up:[0,1,0],coordinateTime:0,properTime:0}},mix:0});
}
for(const s of [0,.62,-.62])cases.push({name:'a0-rim-'+s,scene:{params:{R:2,a:0,h:.4},mouths:[{center:[-7,0,0],basis:I,gluing:{handedness:'flip'}},{center:[7,0,0],basis:I}],objects:[],settings:{step:.055,budget:2048,lightSpeed:1,transferEnabled:false,dynamicScale:1,rayMix:0,fov:45},camera:{mode:'static',state:{chart:3,pair:0,q:[s,.3,0]},forward:[.8,.6,0],up:[0,0,1],coordinateTime:0,properTime:0}},mix:0});
for(const spec of cases.slice(0,12)){const item=structuredClone(spec);item.name+='-boost';item.scene.mouths[1].velocity=[.15,.05,-.1];item.scene.mouths[1].clock=.4;item.scene.mouths[0].gluing.handedness='preserve';cases.push(item);}
for(const i of [2,8,13,17,23]){const item=structuredClone(cases[i]);item.name+='-SI';item.scene.settings.lightSpeed=299792458;item.scene.mouths.forEach(m=>m.unitC=299792458);cases.push(item);}
for(const h of [1.5,1.95])for(const sigma of [-.5,.5]){const item=structuredClone(cases[12]);item.name=`a0-sphere-h${h}-sigma${sigma}`;item.firstRim=true;item.scene.params.h=h;item.scene.camera.state.q=[sigma*h,.3,0];item.scene.camera.forward=[.95,.2,.24];cases.push(item);}
(async()=>{const b=await chromium.launchPersistentContext(path.resolve('tests/artifacts/unified-vulkan-profile'),{channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--no-sandbox']});try{
 const page=await b.newPage();await page.setViewportSize({width:9,height:9});
 await page.addInitScript(()=>{const source=WebGL2RenderingContext.prototype.shaderSource;WebGL2RenderingContext.prototype.shaderSource=function(shader,s){
  // The CPU reference propagates geodesics without material occlusion. Even
  // objects:[] creates mouth labels, which must not terminate this GPU probe.
  s=s.replace('float scene4(int chart,vec3 ro,vec3 rd,float rayTime,float rayDT){','float scene4(int chart,vec3 ro,vec3 rd,float rayTime,float rayDT){return FAR;');
  // Thick negative-b interiors can retain a ray through many face/rim cycles.
  // Compare their FIRST seam event, not unrelated finite propagation budgets.
  s=s.replace('if(side!=0.){rimToFace(chart,q,v,side);','if(side!=0.){if(uDebug==105){outColor=vec4(0.);return;}if(uDebug==106){outColor=vec4(rayTime,q);return;}if(uDebug==107){outColor=vec4(rayDT,v)*rayScale;return;}rimToFace(chart,q,v,side);');
  return source.call(this,shader,s);
 };const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await page.goto(pathToFileURL(file).href);await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:300000,polling:100});
 const render=await page.evaluate(()=>portalDebug.getState().render);assert(render.ready,JSON.stringify(render));assert(/Vulkan/.test(render.renderer));
 const context=vm.createContext({console,Blob,TextEncoder}),original=fs.readFileSync(file,'utf8');
 for(const m of [...original.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(m[2],context);
 const report={file,tag,rows:[]};
 const selected=cases;
 for(const spec of selected){
  if(process.env.RAY_CASE&&!spec.name.includes(process.env.RAY_CASE))continue;
  const probes=await page.evaluate(spec=>{const d=portalDebug;d.setScene(spec.scene);d.setPaused(true);d.renderOnce();const gl=d.gl;gl.getExtension('EXT_color_buffer_float');const t=gl.createTexture(),f=gl.createFramebuffer();gl.activeTexture(gl.TEXTURE15);gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,9,9,0,gl.RGBA,gl.FLOAT,null);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);
   const output={};for(const debug of [5,6,7]){d.setSettings({debug:debug+(spec.firstRim?100:0),rayMix:spec.mix});d.renderOnce();const a=new Float32Array(9*9*4);gl.readPixels(0,0,9,9,gl.RGBA,gl.FLOAT,a);output[debug]=a;}
   const rows=[],tan=Math.tan(spec.scene.settings.fov*Math.PI/360);for(const y of [0,2,4,6,8])for(const x of [0,2,4,6,8]){const at=(y*9+x)*4,local=[(2*(x+.5)-9)/9*tan,(2*(y+.5)-9)/9*tan,1],k=d.camera.ray(local,spec.mix===1).k;rows.push({x,y,k,gpu:Array.from(output[7].slice(at,at+4)),status:output[5][at],position:Array.from(output[6].slice(at,at+4))});}
   gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(f);gl.deleteTexture(t);return {rows,camera:d.getState().camera,glError:gl.getError()};
  },spec);
  const g=new context.PortalGeometry({...spec.scene.params,mouths:JSON.parse(JSON.stringify(spec.scene.mouths))});context.ProperPortal.setup(g);g.stepAngle=.006;g.maxSteps=8192;const rows=[];
  // Continue far enough to include a second mouth after exiting an initial
  // interior chart. Six units truncated exactly those valid re-entry rays.
  for(const r of probes.rows){let cpu;
   if(spec.firstRim){
    let current={state:spec.scene.camera.state,time:spec.scene.camera.coordinateTime,k:r.k},found=false;
    for(let n=0;n<10000;n++){
     const next=g.advance4(current.state,current.time,current.k,.02);assert(next.ok,next.reason);
     if(next.state.chart===1||next.state.chart===2){
      let lo=0,hi=.02;for(let j=0;j<24;j++){const mid=(lo+hi)/2,q=g.advance4(current.state,current.time,current.k,mid);if(q.state.chart===1||q.state.chart===2)hi=mid;else lo=mid;}
      cpu=g.advance4(current.state,current.time,current.k,hi);const rim=g.faceToRim(cpu.state,cpu.k.slice(1),[]);cpu.state=rim.state;cpu.k=[cpu.k[0],...rim.dir];found=true;break;
     }current=next;
    }assert(found,'Missing CPU first rim exit');
   }else cpu=g.advance4(spec.scene.camera.state,spec.scene.camera.coordinateTime,r.k,60);
   const phase=spec.firstRim?Math.atan2(Math.sin(r.position[3]-cpu.state.q[2]),Math.cos(r.position[3]-cpu.state.q[2])):0;
   const eventError=spec.firstRim?Math.hypot(r.position[0]-cpu.time,r.position[1]-cpu.state.q[0],r.position[2]-cpu.state.q[1],phase):0;
   rows.push({...r,cpu:cpu.k,cpuPosition:[cpu.time,...cpu.state.q],cpuOK:cpu.ok,cpuChart:cpu.state.chart,transitions:cpu.transitions,eventError,error:Math.hypot(...r.gpu.map((x,i)=>x-cpu.k[i]))});
  }
  const summary={camera:probes.camera,name:spec.name,glError:probes.glError,maxError:Math.max(...rows.map(r=>r.error)),maxEventError:Math.max(...rows.map(r=>r.eventError)),failed:rows.filter(r=>r.status!==0||!r.cpuOK||r.cpuChart!==(spec.firstRim?3:0)).length,rows};report.rows.push(summary);fs.writeFileSync(`tests/artifacts/realtime-rays-${tag}.json`,JSON.stringify(report,null,2));console.log(JSON.stringify({...summary,camera:undefined,rows:undefined}));
 }
 assert(report.rows.every(r=>r.glError===0&&r.failed===0));assert(report.rows.every(r=>r.maxError<.0005&&r.maxEventError<.0005));console.log('PASS',report.rows.length*25,'Vulkan rays');
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});


