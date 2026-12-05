const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=path.resolve(__dirname,"../desk-portal-light"),prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,'desk.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<200;i++){if(await ev('!!window.portalEmbedding?.getStatus().total'))break;await delay(100)}
const encoded={};
for(const key of ['initial','prefix','factor','rest','delta'])encoded[key]=fs.readFileSync(path.join(dir,key+'.png')).toString('base64');
const cam=JSON.parse(fs.readFileSync('tmp/desk-solenoid/cams.json','utf8')).desk;
await ev(fs.readFileSync(path.join(dir,'composite.js'),'utf8')+';setupFilm('+JSON.stringify(encoded)+','+JSON.stringify(cam)+')');
const scout=process.argv.includes('--scout'),out=path.join(__dirname,'deskTail');fs.mkdirSync(out,{recursive:true});
const frames=scout?[0,150,205,217,218,219,220,246,272,273,274,275,305,381]:Array.from({length:62},(_,i)=>i);
for(const i of frames){
 const file=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');
 if(!scout&&fs.existsSync(file))continue;
 fs.writeFileSync(file,Buffer.from(await ev('renderFilm('+(381+(i+1)-(i+1)**3/62**2+.5*(i+1)**4/62**3)+')'),'base64'));
 if(!scout&&i%120===0)console.log(i);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});




