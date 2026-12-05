const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,cache=path.join(os.tmpdir(),'portal-ch6-surface-camera'),prof=fs.mkdtempSync(path.join(cache,'chrome-')),file=path.join("C:\\Users\\bcy00\\AppData\\Local\\Temp\\portal-ch6-embedded-return",'desk.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<200;i++){if(await ev('!!window.PortalPaperRender'))break;await delay(100)}
await ev(fs.readFileSync(path.resolve(dir,'../chapter-six-embedded-return/right.js'),'utf8')+';void prepareReturn('+JSON.stringify(JSON.parse(fs.readFileSync(path.join("C:\\Users\\bcy00\\AppData\\Local\\Temp\\portal-ch6-embedded-return",'route.json'))).frames)+')');
const scout=process.argv.includes('--scout'),out=path.join(cache,scout?'desk-scout':'desk');fs.mkdirSync(out,{recursive:true});
const frames=scout?[75, 100, 134, 169, 185, 192, 193, 194, 220, 320, 422, 506, 570, 580, 581, 582, 610, 625, 669]:Array.from({length:613},(_,i)=>i+57);
for(const k of frames){const f=path.join(out,'f'+String(k).padStart(4,'0')+'.jpg');if(!scout&&fs.existsSync(f))continue;
const bg=null;
const p=await ev('returnFrame('+k+')');
fs.writeFileSync(f,Buffer.from(p.jpg,'base64'));fs.writeFileSync(f+'.json',JSON.stringify({warp:p.warp,where:p.where}));if(k%120===0)console.log(k);}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});




