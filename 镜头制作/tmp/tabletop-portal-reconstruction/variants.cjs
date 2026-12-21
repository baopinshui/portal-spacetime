const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,'desk.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<200;i++){if(await ev('!!window.portalEmbedding?.getStatus().total'))break;await delay(100)}
const code=fs.readFileSync(path.join(dir,'shot.js'),'utf8'),data=fs.readFileSync(path.join(dir,'fit.json'),'utf8');
const vars=[{size:1.82,spin:0,pivot:[-.36,.93]},{size:1.13,spin:.30,pivot:[.3,-.40]},{size:1.18,spin:-.42,pivot:[.7,-.6]},{size:1.24,spin:-.92,pivot:[.3,-.2]},{size:1.04,spin:.87,pivot:[.1,-.5]},{size:.98,spin:-2.2,pivot:[.2,.4]}];
for(let i=0;i<vars.length;i++){
 await ev(code+';setup('+data+','+JSON.stringify(vars[i])+')');
 fs.writeFileSync(path.join(dir,'compose-'+i+'.jpg'),Buffer.from(await ev('renderDeskShot(1,960)'),'base64'));
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});




