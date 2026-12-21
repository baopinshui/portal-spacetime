const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,'desk.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<200;i++){if(await ev('!!window.portalEmbedding?.getStatus().total'))break;await delay(100)}
const code=fs.readFileSync(path.join(dir,'shot.js'),'utf8'),data=fs.readFileSync(path.join(dir,'fit.json'),'utf8');
const vars=[{size:1.08,spin:-1.30,pivot:[.0,-.8]},{size:1.05,spin:-1.65,pivot:[.75,-1.0]},{size:1.20,spin:1.65,pivot:[-.6,.9]},{size:1.12,spin:1.10,pivot:[-1.9,.0]},{size:1.15,spin:-2.78,pivot:[-.45,1.0]},{size:1.15,spin:2.30,pivot:[.5,.5]}];
for(let i=0;i<vars.length;i++){
 await ev(code+';setup('+data+','+JSON.stringify(vars[i])+')');
 fs.writeFileSync(path.join(dir,'more-'+i+'.jpg'),Buffer.from(await ev('renderDeskShot(1,960)'),'base64'));
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});




