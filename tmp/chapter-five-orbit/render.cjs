const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,out=path.join(dir,process.argv.includes('--whip')?'whip':process.argv.includes('--scout')?'scout':'delivery');fs.mkdirSync(out,{recursive:true});const prof=fs.mkdtempSync(path.join(dir,'chrome-')),html=(process.argv.includes('--native')?s=>s:require('../four-clocks/integer-dial.cjs'))(fs.readFileSync('portal_realtime_v3_3.html','utf8')),file=path.join(out,'scene.html');
const separation = `function touchesMouth(f,m,g){
  // A boost along world z leaves transverse distances unchanged. A support plane
  // separating the whole box from the swept rim rules out contact at every time.
  if(f.U[1]===0&&f.U[2]===0&&f.U[3]===0&&m.velocity[0]===0&&m.velocity[1]===0&&Math.abs(m.basis[2][2])===1){
    const x=f.O[1]-m.center[0],y=f.O[2]-m.center[1],r=Math.hypot(x,y);
    const support=f.E.reduce((s,e,i)=>s+Math.abs(x*e[1]+y*e[2])*f.half[i],0);
    if(r*r-support>r*(g.R+g.a)+1e-9)return false;
  }`;
const previous=path.resolve(dir,'../classic-sweep-pillar');
const priorShot=fs.readFileSync(path.join(previous,'shot.js'),'utf8').split(" const film=document.createElement('canvas')")[0]
  .replace('window.startSweep=', 'window.openPreviousShot=')+' return {pose, setup, poleAim}; };';
const hook=priorShot+'\n'+fs.readFileSync(path.join(dir,'../chapter-five-markers/finish.js'),'utf8')+'\n'+fs.readFileSync(path.join(dir,'shutter.js'),'utf8')+'\n'+fs.readFileSync(path.join(dir,'shot.js'),'utf8');
const floorLighting = require('../chapter-five-markers/inject.cjs')(html,path.join(dir,'air.glsl')).replaceAll('if(tp>=ts||tp>FAR*.5){','if(uDebug==61){float maskValue=(tp<ts&&tp<FAR*.5&&hitMouth/2==1)?1.:0.;outColor=vec4(vec3(maskValue),1.);return;}if(tp>=ts||tp>FAR*.5){').replace('function build(object,geometry,options={}){', "function build(object,geometry,options={}){if(window.startingGates&&object.id==='incoming-lab-clock'&&!options.properRange)options={...options,properRange:[-Infinity,24]};").replace("function touchesMouth(f,m,g){",separation).replaceAll('int ticks=int(min(floor(abs(reading)/24.)','reading=max(0.,reading);int ticks=int(min(floor(abs(reading)/24.)')
  .replaceAll("uniform bool uDoppler,uColorShift;", "uniform bool uDoppler,uColorShift;uniform float uShiftAmount;")
  .replaceAll("shiftRGB(col,D)", "shiftRGB(col,pow(D,uShiftAmount))")
  .replaceAll("shiftRGB(color,D)", "shiftRGB(color,pow(D,uShiftAmount))")
  .replace("uniform('uColorShift','uniform1i',settings.colorShift?1:0);","uniform('uColorShift','uniform1i',settings.colorShift?1:0);uniform('uShiftAmount','uniform1f',window.shiftAmount??1);")
  .replaceAll('vec3 shadeLit(vec3 base,vec3 n,vec3 rd,float dist,float rough,vec3 sun){',
    'vec3 shadeLit(vec3 base,vec3 n,vec3 rd,float dist,float rough,vec3 sun,float specWeight){')
  .replaceAll('vec3 col=base*light+vec3(spec);','vec3 col=base*light+vec3(spec*specWeight);')
  .replaceAll('shadeLit(base,localN,viewDirection,distance,shape==1?.24:.65,unit(obj(row,12).xyz))',
    'shadeLit(base,localN,viewDirection,distance,shape==1?.24:.65,unit(obj(row,12).xyz),shape==4?.24:1.)');
fs.writeFileSync(file,floorLighting.replace("throw Error('物体的有限体积","throw Error(object.id+' mouth '+m+' 物体的有限体积").replace('  function renderViews(record,main,local){','  window.filmRenderViews=renderViews;\n  function renderViews(record,main,local){').replace('syncParameters();syncCameraUI();initialize();',()=>hook+'\nsyncParameters();syncCameraUI();initialize();'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
const initial=JSON.parse(fs.readFileSync(path.join(previous,'handoff.json'),'utf8'));
const audit=await ev('startSweep('+JSON.stringify(initial)+')');fs.writeFileSync(path.join(out,'audit.json'),JSON.stringify(audit,null,2));console.log('audit',audit.samples.length);
const option=process.argv.find(x=>x.startsWith('--frames='));
const frames=option?option.slice(9).split(',').map(Number):Array.from({length:422},(_,i)=>i);
for(const i of frames){const f=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');
 if(process.argv.includes('--resume')&&fs.existsSync(f))continue;
 fs.writeFileSync(f+'.new',Buffer.from(await ev('sweepFrame('+i+')'),'base64'));fs.renameSync(f+'.new',f);if(i%100===0)console.log('frame',i);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});







