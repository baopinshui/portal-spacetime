const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,prof=fs.mkdtempSync(path.join(dir,'chrome-')),html=fs.readFileSync('portal_realtime_v3_3.html','utf8'),file=path.join(dir,'scene.html');
const hook=fs.readFileSync(path.join(dir,'scene.js'),'utf8')+'\n';
fs.writeFileSync(file,html.replace('syncParameters();syncCameraUI();initialize();',hook+'syncParameters();syncCameraUI();initialize();'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
if(process.argv.includes('--verify-saved')){
 const scene=JSON.parse(fs.readFileSync(path.resolve(dir,'../../剪辑/分镜/无限下落/第七节_无限下落_上下门初态.scene.json'),'utf8'));
 if(!await ev('window.portalDebug.loadDocument('+JSON.stringify(scene)+')'))throw Error('Scene import failed');
 const state=await ev('window.portalDebug.getState()');
 if(JSON.stringify(state.mouths.map(m=>m.center))!==JSON.stringify(scene.mouths.map(m=>m.center)) ||
    JSON.stringify(state.camera.state.q)!==JSON.stringify(scene.camera.state.q))throw Error('Imported pose mismatch');
 const a=scene.mouths[0].center;
 const ray=await ev('window.portalDebug.traceCPU('+JSON.stringify({chart:0,pair:0,q:[a[0],a[1]+1,a[2]]})+',[0,-1,0],2)');
 if(ray.state.chart!==0||ray.state.q[1]<scene.mouths[1].center[1]-2||Math.abs(ray.dir[1]+1)>1e-7)throw Error('Vertical passage mismatch');
 console.log('Verified native scene import and downward passage');
}else{
const {image,scene,renderer,ray}=await ev('stageGravityPair()');
fs.writeFileSync(path.join(dir,'native-end.png'),Buffer.from(image,'base64'));
fs.writeFileSync(path.join(dir,'end.scene.json'),JSON.stringify(scene,null,2));
console.log(JSON.stringify({renderer,ray,centers:scene.mouths.map(m=>m.center),objects:scene.objects.length}));
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});



