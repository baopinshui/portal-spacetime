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
await send('DOM.setFileInputFiles',{nodeId:input,files:[path.resolve('examples/正中翻转_B左A右')]});
let status;
while(Date.now()<timeout){status=await ev('document.querySelector("#studioStatus").textContent');if(status.includes('场景已载入'))break;if(status.includes('载入失败'))throw Error(status);await sleep(500)}
if(!status.includes('场景已载入'))throw Error(status);
await send('Input.dispatchKeyEvent',{type:'keyDown',key:'h',code:'KeyH',windowsVirtualKeyCode:72});await send('Input.dispatchKeyEvent',{type:'keyUp',key:'h',code:'KeyH',windowsVirtualKeyCode:72});
for(const t of [5.5,8.6,12]){
await ev('portalDebug.camera.coordinateTime=portalDebug.camera.properTime='+t+'; portalDebug.renderOnce(); portalDebug.gl.finish(); true');
await sleep(500);const fname='tmp/ccw-same-side-'+t+'.png';
fs.writeFileSync(fname,Buffer.from((await send('Page.captureScreenshot')).data,'base64'));console.log(t,await ev('portalDebug.camera.coordinateTime'),fname);
}
}finally{
p?.close();if(b?.readyState===1)b.send(JSON.stringify({id:10,method:'Browser.close'}));
for(let i=0;i<60&&proc.exitCode===null;i++)await sleep(100);
if(proc.exitCode===null)proc.kill();b?.close();console.log('Closed verification browser',proc.exitCode);
}
})().catch(e=>{console.error(e);process.exitCode=1})
