const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,out=path.join(dir,process.argv.includes('--scout')?'scout':'delivery');fs.mkdirSync(out,{recursive:true});const prof=fs.mkdtempSync(path.join(dir,'chrome-')),html=require('../four-clocks/integer-dial.cjs')(fs.readFileSync('portal_realtime_v3_3.html','utf8')),file=path.join(out,'scene.html');
const hook=fs.readFileSync(path.join(dir,'shot.js'),'utf8');
const floorLighting = html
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
await ev("window.returnDesk=document.createElement('iframe');returnDesk.style.display='none';document.body.appendChild(returnDesk);returnDesk.srcdoc="+JSON.stringify(fs.readFileSync(path.join(dir,'../paper-slide/desk.html'),'utf8'))+";true");
for(let i=0;i<200;i++){if(await ev('!!returnDesk.contentWindow.portalEmbedding?.getStatus().total'))break;await delay(100)}
const scene=JSON.parse(fs.readFileSync('tmp/single-rim/storyboard.json','utf8')).scene;
const pose=null;
const info=await ev('startReturn('+JSON.stringify(scene)+','+JSON.stringify(pose)+')');
console.log(info);
if(!process.argv.includes('--probe')){
const frames=process.argv.includes('--check')?[0,24,54,72,90,124,168,245,500,830,970].filter(i=>i<info.frames):Array.from({length:info.frames},(_,i)=>i);
for(const i of frames){if(process.argv.includes('--ending')&&i<207)continue;let f=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');if(process.argv.includes('--resume')&&fs.existsSync(f))continue;fs.writeFileSync(f,Buffer.from(await ev('returnFrame('+i+')'),'base64'));if(i%120===0)console.log(i);}
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});





