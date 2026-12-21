const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,'desk.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<200;i++){if(await ev('!!window.portalEmbedding?.getStatus().total'))break;await delay(100)}
await ev(fs.readFileSync(path.join(dir,'angles.js'),'utf8'));
const poses=[[.32,1.65,1.65,51],[.25,1.35,1.03,62],[.52,2.02,1.55,48],[.12,1.14,.79,64]];
for(let i=0;i<poses.length;i++){await ev('window.testPose='+JSON.stringify(poses[i]));const value=await ev('drawNext(463).toDataURL("image/jpeg",.97).split(",")[1]');fs.writeFileSync(path.join(dir,'pose'+i+'.jpg'),Buffer.from(value,'base64'));}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});








