const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const mode=process.argv[2],dir=__dirname,out=path.join(dir,mode);fs.mkdirSync(out,{recursive:true});
const prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,mode==='desk'?'desk.html':'field.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--allow-file-access-from-files','--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});
if(mode!=='desk'){let state;
for(let j=0;j<900;j++){await delay(250);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break;}
if(!state?.ready)throw Error('Native renderer '+JSON.stringify(state));
console.log('Native ready',state.renderer);
const audit=await ev('startMatched('+JSON.stringify(mode)+','+JSON.stringify({"id": "ground", "name": "四象限地板", "type": "plane", "chart": 0, "position": [0, -3.5, 0], "velocity": [0, 0, 0], "angles": [0, 0, 0], "size": [1.5, 1, 1], "time": 0, "proper": 0, "color": [1, 1, 1], "style": 0})+')');
fs.writeFileSync(path.join(dir,mode+'-audit.json'),JSON.stringify(audit,null,2));
 }else{
for(let j=0;j<150;j++){await delay(100);if(await ev("typeof deskFrame==='function'"))break;}}
const range=(a,b)=>Array.from({length:b-a},(_,i)=>a+i);
const option=process.argv.find(x=>x.startsWith('--frames='));
const frames=option?option.slice(9).split(',').map(Number):(mode==='old'?[...range(0,556),...range(2553,2856)]:mode==='sync'?range(524,1764):range(1719,2598));
for(const i of frames){const f=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');
 if(process.argv.includes('--resume')&&fs.existsSync(f))continue;
 fs.writeFileSync(f,Buffer.from(await ev((mode==='desk'?'deskFrame':'fieldFrame')+'('+i+')'),'base64'));if(i%100===0)console.log('frame',i);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});







