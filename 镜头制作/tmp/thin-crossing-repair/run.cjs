const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const mode=process.argv[2],dir=__dirname,out=path.join(dir,mode);fs.mkdirSync(out,{recursive:true});
const prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,process.argv.includes('--before')?'scene-before.html':'scene.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--allow-file-access-from-files','--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,3500));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});
let state;
for(let j=0;j<900;j++){await delay(250);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break;}
if(!state?.ready)throw Error('Native renderer '+JSON.stringify(state));
const audit=await ev('beginMatched('+JSON.stringify(process.argv.includes('--quarter')?480:process.argv.includes('--half')?960:1920)+','+JSON.stringify(mode==='probe')+')');
fs.writeFileSync(path.join(out,'scene.json'),JSON.stringify(audit,null,2));

const sel=process.argv.find(x=>x.startsWith('--frames=')),frames=sel?sel.slice(9).split(',').map(Number):[1467];
if(mode.includes('bench')){
 for(const k of frames){const r=await ev('benchShot('+k+')');console.log(k,JSON.stringify(r));fs.writeFileSync(path.join(out,'bench'+k+'.json'),JSON.stringify(r));}
}else if(mode==='delivery'){
 for(let k=1138;k<1945;k++){const f=path.join(out,'f'+String(k).padStart(4,'0')+'.jpg');if(process.argv.includes('--resume')&&fs.existsSync(f))continue;fs.writeFileSync(f,Buffer.from(await ev('matchedFrame('+k+')'),'base64'));if(k%200===0)console.log(k);}
}else{
 for(const k of frames)for(const d of (process.argv.includes('--status')?[5]:[0,1,5]))fs.writeFileSync(path.join(out,'f'+k+'-d'+d+'.png'),Buffer.from(await ev('testPixels('+k+','+d+')'),'base64'));
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});







