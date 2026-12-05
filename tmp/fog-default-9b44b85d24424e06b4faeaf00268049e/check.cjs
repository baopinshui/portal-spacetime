const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{
 for(const [v,file] of [[3,'portal_realtime_v3_3.html'],[4,'portal_realtime_dynamic_v4.html']]){
 const html=fs.readFileSync(file,'utf8');
 assert(html.includes('mix(vec3(luma), rgb, 1.10)'));
 if(v===4)assert(!/uFogDistance|float fog=/.test(html));
 const u=pathToFileURL(path.resolve(file)).href,prof=path.join(__dirname,'profile'+v);
 const b=await chromium.launchPersistentContext(prof,{channel:'msedge',headless:false,ignoreDefaultArgs:true,viewport:{width:720,height:480},args:['--remote-debugging-pipe','--user-data-dir='+prof,'--no-first-run','--no-default-browser-check','--no-sandbox','--use-angle=vulkan','--disable-software-rasterizer',u]});
 try {
 const p=b.pages().find(x=>x.url()===u)||b.pages()[0];await p.waitForFunction(v=>v===3?window.portalDebug?.getState().render.ready:window.dynamicLab?.ready,v,{timeout:180000});
 const r=await p.evaluate(v=>{
 const d=v===3?portalDebug:dynamicLab,g=d.gl;
 function sample(){
 if(v===3)d.renderOnce();else d.render();
 const w=g.drawingBufferWidth,h=g.drawingBufferHeight,a=new Uint8Array(w*h*4);g.readPixels(0,0,w,h,g.RGBA,g.UNSIGNED_BYTE,a);
 const rgb=[];for(let i=0;i<a.length;i+=188){rgb.push(a[i],a[i+1],a[i+2]);}return rgb;
 }
 const result={gpu:g.getParameter(g.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)};
 if(v===3){d.setPaused(true);const input=document.getElementById('fogDistance');
 Object.assign(result,{initial:input.valueAsNumber,display:document.getElementById('fogDistanceValue').textContent,fallback:PortalStudioCore.fogDistance(),explicit:PortalStudioCore.fogDistance(170)});
 const initial=sample();d.setSettings({fogDistance:170});const enabled=sample();d.setSettings({fogDistance:0});const off=sample();
 result.changed=off.filter((x,i)=>x!==enabled[i]).length;result.restored=off.every((x,i)=>x===initial[i]);
 }else{d.state.paused=true;const rgb=sample();result.colorCount=new Set(rgb).size;}
 result.error=g.getError();return result;},v);
 console.log(v,r);assert(/Vulkan/i.test(r.gpu)&&!r.error);
 if(v===3)assert(r.initial===0&&r.display==='关闭'&&r.fallback===0&&r.explicit===170&&r.changed>100&&r.restored);else assert(r.colorCount>20);
 }finally{await b.close();}
 }
})().catch(e=>{console.error(e);process.exitCode=1;});
