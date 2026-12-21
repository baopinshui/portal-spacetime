const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const mode=process.argv[2],dir=__dirname,out=path.join(dir,mode);fs.mkdirSync(out,{recursive:true});
const prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,'orbit.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--allow-file-access-from-files','--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,3500));return m.result.result.value}
await send('Page.navigate',{url:'http://127.0.0.1:18732/tmp/chapter-seven-dust-sweep/'+(process.argv.includes('--dynamic')?'dynamic':'frozen')+'.html'});
let state;
for(let j=0;j<900;j++){await delay(250);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break;}
if(!state?.ready)throw Error('Native renderer '+JSON.stringify(state));
if(['depart','exit-scout'].includes(mode))await ev('window.longFilm=true');const audit=await ev('beginCompound('+JSON.stringify(process.argv.includes('--quarter')?480:process.argv.includes('--half')?960:1920)+','+JSON.stringify(process.argv.includes('--hq'))+')');
fs.writeFileSync(path.join(out,'scene.json'),JSON.stringify(audit,null,2));
const range=(a,b)=>Array.from({length:b-a},(_,i)=>a+i);
const option=process.argv.find(x=>x.startsWith('--frames='));
let frames=option?option.slice(9).split(',').map(Number):range(Number(process.env.FIRST),Number(process.env.LAST));
if(mode==='blur')frames=frames.filter(i=>i>=42&&i<2696);

for(const i of frames){const f=path.join(out,'f'+String(i).padStart(4,'0')+('.png'));
 if(process.argv.includes('--resume')&&fs.existsSync(f))continue;
 fs.writeFileSync(f,Buffer.from(await ev('compoundFrame('+i+')'),'base64'));if(i%10===0||option)console.log('frame',i,Date.now());
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});








