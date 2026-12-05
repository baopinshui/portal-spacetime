const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.resolve(dir,'desk.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<200;i++){if(await ev('!!window.portalEmbedding?.getStatus().total'))break;await delay(100)}
await ev(fs.readFileSync(path.join(dir,'film.js'),'utf8')+';void 0');
const scout=process.argv.includes('--scout'),out=path.join(dir,scout?'scout':'frames');fs.mkdirSync(out,{recursive:true});

const keys=Array.from({length:860},(_,i)=>i);
const states=await ev('Array.from({length:860},(_,i)=>axisStory(i))');
fs.writeFileSync(path.join(dir,'states.json'),JSON.stringify(states));
const plate=k=>k<=6?0:k<80?k:k<=158?80:k<=229?k:k<=248?229:k<=306?k:k<=327?306:k<=400?k:k<=421?400:Math.min(k,484);
const frames=scout?[0,48,80,205,229,285,340,400,484]:[...new Set(keys.map(plate))];
fs.writeFileSync(path.join(dir,'plates.json'),JSON.stringify(keys.map(plate)));

for(const i of frames){
 const file=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');
 if(!scout&&fs.existsSync(file))continue;
 fs.writeFileSync(file,Buffer.from(await ev('renderFilm('+i+')'),'base64'));
 if(!scout&&i%120===0)console.log(i);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});




