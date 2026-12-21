const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,out=path.join(dir,process.argv.includes('--scout')?'baseline':'delivery');fs.mkdirSync(out,{recursive:true});const prof=fs.mkdtempSync(path.join(dir,'chrome-')),html=require('../four-clocks/integer-dial.cjs')(fs.readFileSync('portal_realtime_v3_3.html','utf8')),file=path.join(out,'scene.html');
const hook=fs.readFileSync(path.join(dir,'shot.js'),'utf8').replace('  setScene(S);',"  setScene({...S,objects:S.objects.filter(o=>!o.id.startsWith('pass-'))});");
// The annotation still uses a matte floor. Keep the original specular lobe on the clocks and rims.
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
const scene=JSON.parse(fs.readFileSync('tmp/single-rim/storyboard.json','utf8')).scene;
const info=await ev('startReturn('+JSON.stringify(scene)+')');
fs.writeFileSync(path.join(dir,'track.json'),JSON.stringify(await ev('clockAudit'),null,2));console.log(JSON.stringify(info));
if(!process.argv.includes('--probe')){
const frames=process.argv.includes('--check')?[0,10,25,45,65,85,105,125,145,165,186,248,308,366,428,488,529]:Array.from({length:info.frames},(_,j)=>j);
for(const i of frames){let f=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');if(process.argv.includes('--resume')&&fs.existsSync(f))continue;fs.writeFileSync(f,Buffer.from(await ev('returnFrame('+i+')'),'base64'));if(i%120===0)console.log(i);if(process.argv.includes('--check'))console.log(await ev('frameDiagnostics'));}
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});




