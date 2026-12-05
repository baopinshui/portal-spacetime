const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{
const scene=JSON.parse(fs.readFileSync('examples/swept-object.json','utf8')),u=pathToFileURL(path.resolve('portal_realtime_v3_3.html')).href;
const profile=path.join(__dirname,'profile');
const ctx=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:false,viewport:{width:640,height:420},ignoreDefaultArgs:true,args:['--user-data-dir='+profile,'--no-sandbox','--remote-debugging-pipe','--use-angle=vulkan','--disable-software-rasterizer','--no-first-run','--no-default-browser-check',u]});
try{const p=ctx.pages().find(x=>x.url()===u)||ctx.pages()[0];await p.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:150000});
for(const label of ['original','short']){
 if(label==='short')scene.scene.params.h=2*scene.scene.params.a/Math.PI;
 const data=await p.evaluate(async doc=>{const d=portalDebug,s=portalStudio;try{await d.loadDocument(doc);}catch(err){return {loadError:String(err),status:document.querySelector('#studioStatus')?.textContent};}
 const geom=d.geometry;const states=[];for(const t of [0,12,16,17,19,21,30,39.9]){s.seek(t);const c=d.camera;states.push({t,chart:c.state.chart,q:c.state.q.map(n=>+n.toFixed(3)),err:c.lastError});}
 return {params:d.getState().params,halfLength:geom.L,light:d.getState().settings.lightSpeed,rate:d.getState().settings.timeScale,duration:s.total,objects:d.getState().objects.map(o=>[o.type,o.name]),states,error:s.lastError};},scene);
 console.log(label,JSON.stringify(data));
}
}finally{await ctx.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
