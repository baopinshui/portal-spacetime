const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,out=path.join(dir,'delivery');fs.mkdirSync(out,{recursive:true});
const prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(out,'scene.html');
const previous=path.resolve(dir,'../chapter-five-orbit/delivery');
let html=fs.readFileSync(path.join(previous,'scene.html'),'utf8');
const hook=fs.readFileSync(path.join(dir,'shot.js'),'utf8'),a=html.indexOf('window.startSweep=async function(source)'),b=html.indexOf('syncParameters();syncCameraUI();initialize();',a);
if(a<0||b<a)throw Error('Invalid shot entry point');
html=html.slice(0,a)+hook+'\n'+html.slice(b);
function patch(from,to){if(!html.includes(from))throw Error(from);html=html.replaceAll(from,to);}
patch('uniform vec4 uCamU,uCamRight,uCamUp,uCamForward;', 'uniform float uCageVisible,uBaseCellX;uniform vec4 uCamU,uCamRight,uCamUp,uCamForward;');
patch('int shape=int(info.w+.5);\n    vec2 life=', 'int shape=int(info.w+.5);if(shape==2&&uCageVisible<.5)continue;\n    vec2 life=');
patch('if(shape==0||shape==2)base=boxChecker', 'if(shape==0)base=boxChecker');
patch('base=floorMaterial(pos,max(obj(row,5).x,.01),fp);', 'pos.x*=uBaseCellX;base=floorMaterial(pos,max(obj(row,5).x,.01),fp);');
patch('if(shape==0){vec3 emissive=', 'if(shape==2)color=mix(color,1.85*info.xyz,.76);if(shape==0){vec3 emissive=');
// Geometry is shown on the same simultaneous slice as the preceding shot.
// With stationary mouths, the spatial direction and the Doppler ratio of the
// optical ray coincide with the direction and ratio at this material hit.
const freq='sourceEnergy=emitterFrequency(K,nearestAttached?nearestAttachedU:obj(row,1),rayScale);';
patch(freq, freq+'if(uRayMix==1.&&uColorShift&&abs(sourceEnergy-1.)>1.e-6)color=shiftRGB(color,pow(1./sourceEnergy,uShiftAmount));');
fs.writeFileSync(file,html);
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
const initial=JSON.parse(fs.readFileSync(path.join(previous,'audit.json'),'utf8')).landing;
const audit=await ev('startBoost('+JSON.stringify(initial)+')');fs.writeFileSync(path.join(out,'audit.json'),JSON.stringify(audit,null,2));console.log('audit',audit.samples.length);
const option=process.argv.find(x=>x.startsWith('--frames='));
const frames=option?option.slice(9).split(',').map(Number):Array.from({length:291},(_,i)=>i);
for(const i of frames){const f=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');
 if(process.argv.includes('--resume')&&fs.existsSync(f))continue;
 fs.writeFileSync(f,Buffer.from(await ev('boostFrame('+i+')'),'base64'));if(i%100===0)console.log('frame',i);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});







