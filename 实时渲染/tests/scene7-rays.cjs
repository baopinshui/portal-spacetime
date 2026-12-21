const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const file=path.resolve(process.argv[2]||'portal_realtime_v3_3.html'),tag=process.argv[3]||'current';
(async()=>{const b=await chromium.launchPersistentContext(path.resolve('tests/artifacts/unified-vulkan-profile'),{channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});try{const p=await b.newPage();await p.setViewportSize({width:1912,height:994});
 await p.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await p.goto(pathToFileURL(file).href);await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:300000,polling:100});
 const startup=await p.evaluate(()=>portalDebug.getState().render);if(!startup.ready)throw Error(JSON.stringify(startup));
 const scene=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (7).json','utf8'));
 if(process.env.RAY_STEP)scene.settings.step=+process.env.RAY_STEP;
 const result=await p.evaluate(scene=>{const d=portalDebug;d.setScene(scene);d.setPaused(true);d.renderOnce();const g=d.gl;g.getExtension('EXT_color_buffer_float');const f=g.createFramebuffer(),t=g.createTexture();g.activeTexture(g.TEXTURE15);g.bindTexture(g.TEXTURE_2D,t);g.texImage2D(g.TEXTURE_2D,0,g.RGBA32F,1912,994,0,g.RGBA,g.FLOAT,null);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);g.bindFramebuffer(g.FRAMEBUFFER,f);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,t,0);
 const images={};for(const debug of [5,6,7]){d.setSettings({debug});d.renderOnce();const pixels=new Float32Array(1912*994*4);g.readPixels(0,0,1912,994,g.RGBA,g.FLOAT,pixels);images[debug]=pixels;}
 const pixels=[];for(let y=100;y<950;y+=85)for(let x=100;x<1850;x+=90)pixels.push([x,y]);for(const x of [891,893,895,898,981,984,986])pixels.push([x,600]);
 const rows=[],tan=Math.tan(scene.settings.fov*Math.PI/360),E=scene.camera.E,geom=d.geometry;geom.stepAngle=.0045;geom.maxSteps=20000;
 for(const [x,y] of pixels){const at=((993-y)*1912+x)*4,s=images[5][at],X=Array.from(images[6].slice(at,at+4)),K=Array.from(images[7].slice(at,at+4));if(s!==0){rows.push({x,y,status:s*255});continue;}
  const v=[(2*(x+.5)-1912)/1912*tan,(2*(993-y+.5)-994)/1912*tan,1],n=Math.hypot(...v),k=[-1,...[1,2,3].map(j=>E.reduce((s,e,i)=>s+v[i]/n*e[j],0))];
  const cpu=d.trace4(scene.camera.state,0,k,-X[0]+.001),error=Math.hypot(...K.map((x,i)=>x-cpu.k[i]));let posError=null;if(cpu.state.chart===0)posError=Math.hypot(...X.slice(1).map((x,i)=>x-(cpu.state.q[i]-.001*cpu.k[i+1])));rows.push({x,y,status:0,error,posError,ok:cpu.ok,chart:cpu.state.chart});
 }
 return {rows,glError:g.getError()};},scene);
 fs.writeFileSync(`tests/artifacts/scene7-rays-${tag}.json`,JSON.stringify(result,null,2));const ok=result.rows.filter(r=>r.status===0);console.log({rays:result.rows.length,complete:ok.length,maxDirectionError:Math.max(...ok.map(r=>r.error)),maxPositionError:Math.max(...ok.map(r=>r.posError||0)),glError:result.glError});
 assert.equal(result.glError,0);assert.equal(ok.length,result.rows.length,'All probe rays must complete');assert(ok.every(r=>r.ok));assert(ok.every(r=>r.error<.001));
 }finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
