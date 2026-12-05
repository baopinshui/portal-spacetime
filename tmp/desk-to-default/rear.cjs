const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,prof=fs.mkdtempSync(path.join(dir,'chrome-')),html=fs.readFileSync('portal_realtime_v3_3.html','utf8'),file=path.join(dir,'rear.html');
const hook='function matchCamera(n){const cams=[[-18,8,-20],[-22,11,-17],[-14,9,-24],[-23,7,-12]];return {eye:cams[n],target:[-1.35,1.0,-4.65],verticalFov:42}}'+`window.firstPair=()=>({params:{...params},mouths:geometry.mouths.slice(0,2).map(m=>({center:m.center,basis:m.basis})),objects:sceneObjects.length});window.matchFrame=n=>{cancelAnimationFrame(raf);studioExportSize=[1920,1080];resize();const {eye,target,verticalFov}=matchCamera(n);const delta=target.map((v,j)=>v-eye[j]);settings.fov=360/Math.PI*Math.atan((16/9)*Math.tan(verticalFov*Math.PI/360));camera.reset({chart:0,pair:0,q:eye},delta.map(x=>x/Math.hypot(...delta)),[0,1,0]);camera.coordinateTime=n/60;camera.properTime=n/60;draw(null,true);return canvas.toDataURL('image/jpeg',.98).split(',')[1]};`;
fs.writeFileSync(file,html.replace('syncParameters();syncCameraUI();initialize();',hook+'syncParameters();syncCameraUI();initialize();'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
const geometryData=await ev('window.firstPair()');fs.writeFileSync(path.join(dir,'pair.json'),JSON.stringify(geometryData,null,2));console.log(geometryData);
const check=process.argv.includes('--check');const frames=check?[0,1,2,3]:Array.from({length:595-348},(_,i)=>348+i);
for(const i of frames){const buf=Buffer.from(await ev('window.matchFrame('+i+')'),'base64');fs.writeFileSync(path.join(dir,'rear'+i+'.jpg'),buf);if(i%80===0)console.log(i);}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});



