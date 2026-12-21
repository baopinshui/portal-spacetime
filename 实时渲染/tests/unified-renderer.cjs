const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{
 const vulkan=process.argv.includes('--vulkan'),hardware=vulkan||process.argv.includes('--hardware'),backend=vulkan?'vulkan':hardware?'hardware':'software';
 const options={channel:'msedge',headless:true,args:hardware?['--use-angle='+(vulkan?'vulkan':'d3d11'),'--enable-gpu','--disable-software-rasterizer']:['--use-angle=swiftshader','--enable-unsafe-swiftshader']};
 const browser=hardware?await chromium.launchPersistentContext(path.join(__dirname,'artifacts',vulkan?'unified-vulkan-profile':process.argv.includes('--main-only')||process.argv.includes('--reuse-main-cache')?'unified-main-profile':'unified-hardware-profile'),options):await chromium.launch(options);
 process.once('SIGINT',async()=>{await browser.close();process.exitCode=130;});
 try{
  const page=await browser.newPage({viewport:{width:16,height:16}});
  await page.setViewportSize({width:16,height:16});
  page.on('console',m=>console.log('PAGE',m.text()));page.on('pageerror',e=>console.log('ERROR',e.message));
  await page.addInitScript(()=>{
   window.compileCalls=0;window.linkCalls=0;
   for(const [name,counter] of [['compileShader','compileCalls'],['linkProgram','linkCalls']]){const original=WebGL2RenderingContext.prototype[name];WebGL2RenderingContext.prototype[name]=function(...args){window[counter]++;return original.apply(this,args);};}
   const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready)cb(t);});
  });
  const file=path.resolve(__dirname,process.argv.includes('--baseline')?'artifacts/unified-before/portal_realtime_v3_3.html':'../portal_realtime_v3_3.html');
  if(process.argv.includes('--main-only')){
   await page.goto('about:blank');
   const html=fs.readFileSync(file,'utf8').replace("unifiedStages=['finite','thin','singular','solid'];","unifiedStages=['finite'];").replace('if(properTransferSupported())unifiedStages.push','if(false)unifiedStages.push').replace("if(gl.getExtension('EXT_color_buffer_float'))unifiedStages.push","if(false)unifiedStages.push");
   await page.setContent(html);
  }else await page.goto(pathToFileURL(file).href);
  for(let i=0;i<3600;i++){
   const state=await page.evaluate(()=>window.portalDebug?.getState().render);
   if(state?.stopped)throw Error(JSON.stringify(state));
   if(state?.ready)break;
   if(i%30===0)console.log('PREPARING',JSON.stringify({seconds:i,pending:state?.rendererPendingStages,compile:state?.properCompileState,warmup:state?.properWarmup}));
   await page.waitForTimeout(1000);
  }
  assert(await page.evaluate(()=>portalDebug.getState().render.ready),'Startup timeout');
  if(process.argv.includes('--baseline')){console.log('BASELINE',await page.evaluate(()=>portalDebug.getState().render));return;}
  if(process.argv.includes('--main-only')){console.log('MAIN',JSON.stringify(await page.evaluate(()=>portalDebug.getState().render)));return;}
  const report=await page.evaluate(async()=>{
   const d=portalDebug;if(!d.getState().render.ready)throw Error('Startup timeout');d.setPaused(true);
   const initial={compile:compileCalls,link:linkCalls},base=d.getState(),I=[[1,0,0],[0,1,0],[0,0,1]],rows=[];
   for(const c of [.5,1,3,299792458,1e12,1])for(const mode of ['static','inertial','moving','thin','thin-moving','singular']){
    const thin=mode.startsWith('thin'),moving=mode.includes('moving'),v=mode==='inertial'?.1:0;
    const scene={params:{R:2,a:thin?0:mode==='singular'?.1:.3,h:thin?0:mode==='singular'?.3:.12},mouths:[{center:[-7,0,0],basis:I,clock:0},{center:[7,0,0],basis:I,velocity:[0,0,v/c],clock:0,...(moving?{motion:{mode:'loop',keys:[{tau:0,omega:[0,.04/c,0]},{tau:c*2*Math.PI/.04,omega:[0,.04/c,0]}]}}:{})}],objects:[],settings:{lightSpeed:c,timeScale:0,budget:512,transferEnabled:false},camera:{state:{chart:0,q:[-7,0,2]},coordinateTime:2*c,properTime:0,mode:'static',forward:[0,0,-1],up:[0,1,0]}};
    d.setScene(scene);await d.prepareRenderer();
    for(const transferEnabled of [false,true]){d.setSettings({transferEnabled});d.renderOnce();const pixel=new Uint8Array(4);d.gl.readPixels(8,8,1,1,d.gl.RGBA,d.gl.UNSIGNED_BYTE,pixel);rows.push({c,mode,transferEnabled,pixel:[...pixel],error:d.gl.getError(),compile:compileCalls,link:linkCalls});}
   }
   const gl=d.gl,numeric=[],fbo=gl.createFramebuffer(),texture=gl.createTexture();gl.activeTexture(gl.TEXTURE0+2);gl.bindTexture(gl.TEXTURE_2D,texture);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,3,3,0,gl.RGBA,gl.FLOAT,null);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,texture,0);
   if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Float test target incomplete');
   gl.bindFramebuffer(gl.FRAMEBUFFER,null);
   for(const c of [.5,1,3,299792458,1e12])for(const probe of ['moving','thin-moving','rim'])for(const mix of [0,1]){
    const thin=probe==='thin-moving',rim=probe==='rim';
    d.setScene({params:{R:2,a:thin?0:.3,h:thin?0:.12},mouths:[{center:[-7,0,0],basis:I,clock:0},{center:[7,0,0],basis:I,clock:0,...(rim?{}:{motion:{mode:'loop',keys:[{tau:0,omega:[0,.04/c,0]},{tau:c*2*Math.PI/.04,omega:[0,.04/c,0]}]}})}],objects:[],settings:{lightSpeed:c,timeScale:0,budget:1024,transferEnabled:false,debug:7,rayMix:mix},camera:{state:{chart:0,q:rim?[-4.88,.05,1]:[-6.85,.1,1]},coordinateTime:2*c,properTime:0,mode:'static',forward:rim?[0,0,-1]:[.03,.02,-1],up:[0,1,0]}});
    d.setSettings({debug:7,rayMix:mix,transferEnabled:false});d.renderOnce();gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);gl.viewport(0,0,3,3);d.renderOnce({rect:[0,0,3,3],size:[3,3],origin:[0,0]});
    const k=new Float32Array(4);gl.readPixels(1,1,1,1,gl.RGBA,gl.FLOAT,k);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    const ray=d.camera.ray([0,0,1],mix===1).k,cpu=d.trace4(d.camera.state,2*c,ray,8);
    numeric.push({c,probe,thin,mix,gpu:[...k],cpu:cpu.k,cpuOK:cpu.ok&&cpu.transitions>=1,error:Math.hypot(...k.map((x,i)=>x-cpu.k[i])),glError:gl.getError()});
   }
   gl.deleteTexture(texture);gl.deleteFramebuffer(fbo);
   return {initial,rows,numeric,final:{compile:compileCalls,link:linkCalls},render:d.getState().render};
  });
  const out=path.join(__dirname,'artifacts','unified-'+backend+'.json');fs.writeFileSync(out,JSON.stringify(report,null,2));
  for(const r of report.rows){assert.equal(r.error,0,JSON.stringify(r));assert.equal(r.compile,report.initial.compile);assert.equal(r.link,report.initial.link);}
  for(let i=0;i<report.rows.length;i+=2)assert.deepEqual(report.rows[i].pixel,report.rows[i+1].pixel,'transfer/direct centre sample');
  for(const r of report.numeric){assert(r.cpuOK,JSON.stringify(r));assert.equal(r.glError,0);assert(r.error<.0005,JSON.stringify(r));}
  assert.deepEqual(report.final,report.initial);
  console.log('PASS',out,JSON.stringify({initial:report.initial,final:report.final,switches:report.rows.length,rays:report.numeric.length,maxRayError:Math.max(...report.numeric.map(r=>r.error)),render:report.render}));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
