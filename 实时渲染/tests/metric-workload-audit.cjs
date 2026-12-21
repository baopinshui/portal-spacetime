// Exact per-ray counters in test-only shader copies; not used for FPS timing.
const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const saved=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (7).json','utf8'));
const I=[[1,0,0],[0,1,0],[0,0,1]],mouths=[{center:[-7,0,0],basis:I,clock:0},{center:[7,0,0],basis:I,clock:0}];
const cases=[{name:'saved',scene:saved},...['spin','acceleration'].map(name=>({name,scene:{...saved,params:{R:2,a:.3,h:2*.3/Math.PI},mouths:[mouths[0],{...mouths[1],motion:{keys:name==='spin'?[{tau:0},{tau:4,omega:[0,.16,0]},{tau:44,omega:[0,.16,0]},{tau:48}]:[{tau:0},{tau:3,a:[0,0,.025]},{tau:6},{tau:9,a:[0,0,-.025]},{tau:12},{tau:15,a:[0,0,-.025]},{tau:18},{tau:21,a:[0,0,.025]},{tau:24}]}}],objects:[],camera:{mode:'static',state:{chart:0,q:[7,.1,5]},forward:[0,0,-1],up:[0,1,0],coordinateTime:12,properTime:0}}}))];
if(process.env.THICKNESS){cases.length=0;const base=JSON.parse(fs.readFileSync('tests/artifacts/thickness-pacing-before.json','utf8')).live.state;
 for(const motion of ['inertial','dual'])for(const h of [.19,.021,.019,.006,.002]){
  const scene=structuredClone(base);scene.params={R:2,a:motion==='dual'?h*Math.PI/2:.3,h};scene.camera.coordinateTime=12;
  if(motion==='inertial')for(const m of scene.mouths)delete m.motion;
  cases.push({name:motion+'-'+h,scene});
 }
}
const versions=process.argv.includes('--current')?{current:process.env.HTML||'portal_realtime_v3_3.html'}:{old:'tests/artifacts/common-flat-before/portal_realtime_v3_3.html',new:'tests/artifacts/scene7-before/portal_realtime_v3_3.html'};
(async()=>{
 const b=await chromium.launchPersistentContext(path.resolve('tests/artifacts/unified-vulkan-profile'),{channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});
 const report={resolution:[956,497],rows:[]};
 try{for(const [version,file] of Object.entries(versions)){
  let html=fs.readFileSync(file,'utf8');html=html.replace(/(<script id="fragmentShader"[^>]*>)([\s\S]*?)(<\/script>)/,(_,a,s,c)=>{
   const flow=s.includes('void pgUnitFlow(')?'pgUnitFlow':'pgFlow';s=s.replace('void '+flow+'(', 'int auditFlows=0;\nvoid '+flow+'(').replace('out vec4 dz,out vec4 dp){','out vec4 dz,out vec4 dp){auditFlows++;');
   if(process.env.FAULT){s=s.replace('struct PG{','vec4 auditZ,auditP,auditK,auditD,auditNext,auditMomentum,auditA,auditB,auditC;float auditH;\nstruct PG{').replace('  vec4 next,momentum,mean,v1,d1,C,Cp;','  bool auditRecord=pgUnitInside(chart,Z);if(auditRecord){auditZ=Z;auditP=p;auditK=v0;auditD=d0;auditH=h;}\n  vec4 next,momentum,mean,v1,d1,C,Cp;').replace('  bool boundary=!pgUnitInside(chart,next);','  if(auditRecord){auditA=3.*mean-2.*v0-v1+C;auditB=v0+v1-2.*mean-2.*C;auditC=C;}\n  bool boundary=!pgUnitInside(chart,next);').replace('  Z=next;p=momentum;','  if(auditRecord){auditNext=next;auditMomentum=momentum;}\n  Z=next;p=momentum;');}
   if(process.argv.includes('--intersection')){
    s=s.replace('struct PM{','int auditMarch=0,auditLocate=0;\nstruct PM{').replaceAll('for(int j=0;j<uProperLimits.y;j++){','for(int j=0;j<uProperLimits.y;j++){auditMarch++;').replace('float seed,bool near){','float seed,bool near){auditLocate++;');
   }
   const anchor='  if(uDebug==6){outColor=vec4(rayTime,q);return;}';assert(s.includes(anchor));
   s=s.replace(anchor,(process.env.FAULT?'if(uDebug==12){outColor=auditZ;return;}if(uDebug==13){outColor=auditP;return;}if(uDebug==14){outColor=auditK;return;}if(uDebug==15){outColor=auditD;return;}if(uDebug==16){outColor=auditNext;return;}if(uDebug==17){outColor=auditMomentum;return;}if(uDebug==18){outColor=vec4(auditH);return;}if(uDebug==19){outColor=auditA;return;}if(uDebug==20){outColor=auditB;return;}if(uDebug==21){outColor=auditC;return;}\n':'')+'  if(uDebug==11){outColor=vec4(maxError,float(chart),rayTime,rayDT);return;}\n  if(uDebug==10){outColor=vec4('+ (process.argv.includes('--intersection')?'float(auditMarch),float(auditLocate)':'float(totalSteps),float(rimSteps)') +',float(auditFlows),singular?1.:(unresolvedMouth?4.:(failed?3.:(done?0.:2.))));return;}\n'+anchor);return a+s+c;
  });
  const copy=path.resolve(`tests/artifacts/metric-workload-${version}.html`);fs.writeFileSync(copy,html);
  const p=await b.newPage();await p.setViewportSize({width:956,height:497});
  await p.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready)cb(t);});});
  console.log('LOAD workload',version);await p.goto(pathToFileURL(copy).href);await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:300000,polling:100});const state=await p.evaluate(()=>portalDebug.getState().render);assert(state.ready,JSON.stringify(state));
  for(const {name,scene} of cases){if(process.env.CASE&&!name.includes(process.env.CASE))continue;
   const result=await p.evaluate(({scene,fault})=>{
    const d=portalDebug;d.setScene(scene);d.setSettings({debug:10,transferEnabled:false,dynamicScale:1});d.setPaused(true);d.renderOnce();
    const g=d.gl;g.getExtension('EXT_color_buffer_float');const f=g.createFramebuffer(),t=g.createTexture();g.activeTexture(g.TEXTURE15);g.bindTexture(g.TEXTURE_2D,t);g.texImage2D(g.TEXTURE_2D,0,g.RGBA32F,956,497,0,g.RGBA,g.FLOAT,null);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);g.bindFramebuffer(g.FRAMEBUFFER,f);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,t,0);if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('Incomplete FBO');
    d.renderOnce();const data=new Float32Array(956*497*4);g.readPixels(0,0,956,497,g.RGBA,g.FLOAT,data);
    const failures=[];for(let i=0;i<data.length;i+=4)if(data[i+3]!==0&&failures.length<10)failures.push({x:i/4%956,y:Math.floor(i/4/956),status:data[i+3],steps:data[i]});
    if(failures.length)for(const debug of fault?[6,7,11,12,13,14,15,16,17,18,19,20,21]:[11]){d.setSettings({debug});d.renderOnce();for(const r of failures){const a=new Float32Array(4);g.readPixels(r.x,r.y,1,1,g.RGBA,g.FLOAT,a);r[debug]=[...a];}}
    g.bindFramebuffer(g.FRAMEBUFFER,null);g.deleteFramebuffer(f);g.deleteTexture(t);
    const hist=[{}, {}, {}],status={};let nonzero=0;for(let i=0;i<data.length;i+=4){for(let k=0;k<3;k++)hist[k][data[i+k]]=(hist[k][data[i+k]]||0)+1;status[data[i+3]]=(status[data[i+3]]||0)+1;if(data[i+1]>0)nonzero++;}
    const count=data.length/4,stats=hist.map(h=>{const keys=Object.keys(h).map(Number).sort((a,b)=>a-b),sum=keys.reduce((s,k)=>s+k*h[k],0);let accum=0,p95=null,p99=null;for(const k of keys){accum+=h[k];if(p95===null&&accum>=count*.95)p95=k;if(p99===null&&accum>=count*.99)p99=k;}return {mean:sum/count,max:keys.at(-1),p95,p99};});
    return {params:d.getState().params,stats,status,failures,integratedFraction:nonzero/count,hist,glError:g.getError()};
   },{scene,fault:!!process.env.FAULT});report.rows.push({version,case:name,...result});console.log(JSON.stringify({version,case:name,...result,hist:undefined}));fs.writeFileSync('tests/artifacts/metric-workload-'+(process.argv.includes('--current')?'current':'audit')+(process.argv.includes('--intersection')?'-intersection':'')+'.json',JSON.stringify(report,null,2));
  }await p.close();
 }}finally{await b.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
