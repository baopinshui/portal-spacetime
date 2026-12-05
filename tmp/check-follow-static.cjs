const fs=require('fs'),path=require('path'),{spawn}=require('child_process'),{pathToFileURL}=require('url');
const sleep=n=>new Promise(f=>setTimeout(f,n));
async function ws(url){const w=new WebSocket(url);await new Promise((ok,no)=>{w.onopen=ok;w.onerror=no});return w}
function api(w){let id=0;const map=new Map();w.onmessage=e=>{const m=JSON.parse(e.data);if(map.has(m.id)){const [ok,no]=map.get(m.id);map.delete(m.id);m.error?no(Error(m.error.message)):ok(m.result)}};return (method,params={})=>new Promise((ok,no)=>{map.set(++id,[ok,no]);w.send(JSON.stringify({id,method,params}))})}
(async()=>{
const profile=fs.mkdtempSync(path.resolve('tmp','b-ccw-facing-'));
const html=pathToFileURL(path.resolve('portal_realtime_v3_3.html')).href;
const proc=spawn('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',['--user-data-dir='+profile,'--use-angle=vulkan','--no-sandbox','--no-first-run','--disable-extensions','--remote-debugging-port=0','--window-size=1080,740',html],{stdio:'ignore'});
let b,p;
try{
const timeout=Date.now()+200000;let port,endpoint;
while(Date.now()<timeout){try{[port,endpoint]=fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').trim().split(/\r?\n/);break}catch{await sleep(300)}}
b=await ws('ws://127.0.0.1:'+port+endpoint);let target;
while(Date.now()<timeout&&!target){target=(await(await fetch('http://127.0.0.1:'+port+'/json/list')).json()).find(t=>t.url===html);if(!target)await sleep(250)}
p=await ws(target.webSocketDebuggerUrl);const send=api(p);
const ev=async(expression)=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.exception.description);return r.result.value;};
await send('Emulation.setDeviceMetricsOverride',{width:960,height:540,deviceScaleFactor:1,mobile:false});
while(Date.now()<timeout&&!await ev('window.portalDebug?.getState()?.render?.ready'))await sleep(400);
const root=(await send('DOM.getDocument')).root.nodeId;
const input=(await send('DOM.querySelector',{nodeId:root,selector:'#sceneFolderFiles'})).nodeId;
await send('DOM.setFileInputFiles',{nodeId:input,files:[path.resolve('examples/向右跟拍_B入A出碰撞')]});
let status;
while(Date.now()<timeout){status=await ev('document.querySelector("#studioStatus").textContent');if((status.includes('分镜已载入')||status.includes('分镜均已载入')||status.includes('分镜')&&await ev('!!window.portalStudio?.getStatus().loaded')))break;if(status.includes('载入失败'))throw Error(status);await sleep(500)}
if(!(status.includes('分镜已载入')||status.includes('分镜均已载入')||status.includes('分镜')&&await ev('!!window.portalStudio?.getStatus().loaded')))throw Error(status);
await ev('portalStudio.clean(true);true');
const length=await ev('portalStudio.getStatus().total');console.log('loaded',length);
for(const t of [0,3.8,5.1,10,15.5,17.5,18.8,length-.15,length-1/60]){
 const data=await ev('(()=>{portalStudio.seek('+t+',true);const c=portalStudio.getFrame();return c.toDataURL("image/jpeg",.90).split(",")[1]})()');
 fs.writeFileSync('tmp/follow-check-'+t.toFixed(2)+'.jpg',Buffer.from(data,'base64'));console.log('frame',t);
}
if(process.argv.includes('--video')){
const opts={width:1920,height:1080,fps:60,bitrate:36000000,download:false};
await ev('window.followResult=null;window.followErr=null;portalStudio.exportVideo('+JSON.stringify(opts)+').then(x=>window.followResult=x).catch(e=>window.followErr=e.message);true');
while(true){await sleep(4000);const [sz,err,msg]=await ev('[window.followResult?.size,window.followErr,document.querySelector("#studioStatus").textContent]');if(err)throw Error(err);console.log(msg);if(sz)break;}
const size=await ev('window.followResult.size');const dest='视频输出/逆时针B门吞入_A门出射_向右跟拍碰撞.webm.building';
const fd=fs.openSync(dest,'w');try{for(let i=0;i<size;i+=786432){const b=await ev('new Promise(r=>{let f=new FileReader();f.onload=()=>r(f.result.split(",")[1]);f.readAsDataURL(window.followResult.slice('+i+','+(i+786432)+'))})');fs.writeSync(fd,Buffer.from(b,'base64'));}}finally{fs.closeSync(fd)}
fs.renameSync(dest,dest.slice(0,-9));console.log('saved video',size);
}
}finally{
p?.close();if(b?.readyState===1)b.send(JSON.stringify({id:10,method:'Browser.close'}));
for(let i=0;i<60&&proc.exitCode===null;i++)await sleep(100);
if(proc.exitCode===null)proc.kill();b?.close();console.log('Closed verification browser',proc.exitCode);
}
})().catch(e=>{console.error(e);process.exitCode=1})

