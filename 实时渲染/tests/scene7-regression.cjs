const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
const file=path.resolve(process.argv[2]||'portal_realtime_v3_3.html'),tag=process.argv[3]||'current';
const saved=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_scene (7).json','utf8'));
const width=+(process.env.SCENE_WIDTH||1912),height=Math.round(width*994/1912),median=a=>a.sort((x,y)=>x-y)[Math.floor(a.length/2)];
(async()=>{const b=await chromium.launchPersistentContext(path.resolve('tests/artifacts/unified-vulkan-profile'),{channel:'msedge',headless:true,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer']});try{
 const p=await b.newPage();await p.setViewportSize({width,height});const errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await p.goto(pathToFileURL(file).href);await p.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:300000,polling:100});
 const state=await p.evaluate(()=>portalDebug.getState());if(!state.render.ready)throw Error(JSON.stringify(state.render));console.log('READY',tag,state.render.renderer);
 const report={tag,renderer:state.render.renderer,resolution:[width,height],rows:[]};
 const cases=[{name:'saved',scene:saved},...([0,20,100,10000].map(t=>({name:'loop-'+t,scene:{...saved,camera:{mode:'static',state:{chart:0,q:[1.8,.7,0]},forward:[-.2,-.1,1],up:[0,1,0],coordinateTime:t,properTime:t}}})))];
 for(const {name,scene} of cases){if(process.env.SCENE_CASE&&!name.startsWith(process.env.SCENE_CASE))continue;
  const result=await p.evaluate(async({scene,profile,debug})=>{const d=portalDebug;d.setScene(scene);d.setPaused(true);if(debug)d.setSettings({debug});const g=d.gl,e=g.getExtension('EXT_disjoint_timer_query_webgl2'),samples=[];for(let i=0;i<(profile?14:1);i++){const q=g.createQuery();g.beginQuery(e.TIME_ELAPSED_EXT,q);d.renderOnce();g.endQuery(e.TIME_ELAPSED_EXT);g.flush();while(!g.getQueryParameter(q,g.QUERY_RESULT_AVAILABLE))await new Promise(r=>setTimeout(r,2));if(g.getParameter(e.GPU_DISJOINT_EXT))throw Error('Disjoint');if(i>=4)samples.push(g.getQueryParameter(q,g.QUERY_RESULT)/1e6);g.deleteQuery(q);}d.renderOnce();const canvas=g.canvas.toDataURL();return {samples,canvas,glError:g.getError(),render:d.getState().render,segments:d.segments.filter(s=>s.id==='loopClock')};},{scene,profile:name==='saved',debug:+(process.env.SCENE_DEBUG||0)});
  fs.writeFileSync(`tests/artifacts/scene7-${tag}-${name}.png`,Buffer.from(result.canvas.split(',')[1],'base64'));delete result.canvas;const row={name,fps:result.samples.length?1000/median(result.samples):null,...result};report.rows.push(row);console.log(name,JSON.stringify({fps:row.fps,glError:row.glError,segments:row.segments.length}));fs.writeFileSync(`tests/artifacts/scene7-${tag}.json`,JSON.stringify(report,null,2));
 }if(errors.length)throw Error(errors.join('\n'));
 }finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
