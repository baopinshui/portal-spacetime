const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const mode=process.argv[2],dir=__dirname,out=path.join(dir,'cache',mode);fs.mkdirSync(out,{recursive:true});
const prof=fs.mkdtempSync(path.join(dir,'cache','chrome-')),file="D:\\传送门\\portal_realtime_v3_3.html";
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--allow-file-access-from-files','--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,3500));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});
let state;
for(let j=0;j<900;j++){await delay(250);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break;}
if(!state?.ready)throw Error('Native renderer '+JSON.stringify(state));
const config=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const accepted=await ev('portalDebug.loadDocument('+JSON.stringify(config)+').then(()=>{portalDebug.setPaused(true);return portalDebug.prepareRenderer()}).then(()=>true)');
if(!accepted)throw Error('Scene import failed');
const snap=await ev(`(()=>{const p=portalDebug; p.setPaused(true);p.renderOnce();const g=p.gl,st=p.getState();return {params:st.params,time:st.camera.coordinateTime,dimensions:[g.canvas.width,g.canvas.height],img:g.canvas.toDataURL('image/png').split(',')[1]};})()`);
fs.writeFileSync(path.join(out,'loaded.png'),Buffer.from(snap.img,'base64'));console.log(JSON.stringify([snap.params,snap.time,snap.dimensions]));
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});







