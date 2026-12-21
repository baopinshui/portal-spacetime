const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const mode=process.argv[2],dir=__dirname,out=path.join(dir,mode);fs.mkdirSync(out,{recursive:true});
const prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,'trace.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--allow-file-access-from-files','--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,3500));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});
let state;
for(let j=0;j<900;j++){await delay(250);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break;}
if(!state?.ready)throw Error('Native renderer '+JSON.stringify(state));
const audit=await ev('beginCompound('+JSON.stringify(process.argv.includes('--quarter')?480:process.argv.includes('--half')?960:1920)+','+JSON.stringify(mode==='probe')+')');
fs.writeFileSync(path.join(out,'scene.json'),JSON.stringify(audit,null,2));
const range=(a,b)=>Array.from({length:b-a},(_,i)=>a+i);
const option=process.argv.find(x=>x.startsWith('--frames='));
await ev('window.viewYaw='+Number((process.argv.find(x=>x.startsWith('--yaw='))||'--yaw=-52').slice(6)));
const frames=option?option.slice(9).split(',').map(Number):range(0,1372);

for (const entry of [[768, 0, 5], [4096, 4096, 5], [4096, 4096, 0], [4096, 64, 5], [4096, 64, 0], [4096, 256, 5], [4096, 256, 0]]){
 const f=path.join(out,entry.join('-')+'.png');
 fs.writeFileSync(f,Buffer.from(await ev('compoundFrame('+[frames[0],...entry].join(',')+')'),'base64'));
}
fs.writeFileSync(path.join(out,'info.json'),JSON.stringify(await ev('window.frameInfo'),null,2));ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});







