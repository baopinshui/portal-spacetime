const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,cache=dir,prof=fs.mkdtempSync(path.join(cache,'chrome-')),file=path.resolve(dir,'../chapter-six-axis-flight/desk.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<200;i++){if(await ev('!!window.portalEmbedding?.getStatus().total'))break;await delay(100)}
const shot=fs.readFileSync(path.resolve(dir,'../chapter-six-paper-question/shot.js'),'utf8').replace('window.splitDesk=','window.paperBack=backdrop;window.splitDesk=');
await ev(shot+';setupDesk('+fs.readFileSync(path.resolve(dir,'../chapter-six-axis-flight/math.json'),'utf8')+')');
await ev(fs.readFileSync(path.join(dir,'paper.js'),'utf8')+';void prepareSheet('+fs.readFileSync(path.join(cache,'paper-route.json'),'utf8')+','+JSON.stringify(JSON.parse(fs.readFileSync(path.join(cache,'rays.json'),'utf8')).rays)+')');
const out=path.join(cache,'paper');fs.mkdirSync(out,{recursive:true});
const audit = [];await ev("window.drawnCounts=[];const originalFill=CanvasRenderingContext2D.prototype.fillText;CanvasRenderingContext2D.prototype.fillText=function(s,...rest){window.drawnCounts.push(s);return originalFill.call(this,s,...rest);};void 0");
const ks=process.argv.includes('--scout')?[0,25,70,110,151,175,220,250,288,316,350,385,405,419,450]:Array.from({length:451},(_,i)=>i);
for(const k of ks){
 const f=path.join(out,'f'+String(k).padStart(4,'0')+'.jpg');
 if(fs.existsSync(f)&&!process.argv.includes('--force'))continue;
 const jpg=await ev('paperFrame('+k+')');
 fs.writeFileSync(f,Buffer.from(jpg,'base64'));
 audit.push(await ev('window.drawnCounts.splice(0)'));if(k%150===0)console.log(k);
}
fs.writeFileSync(path.join(dir,'counts-rendered.json'),JSON.stringify(audit));ws.close();
}finally{chrome.kill()}
})().catch(e=>{console.error(e);process.exit(1)});
