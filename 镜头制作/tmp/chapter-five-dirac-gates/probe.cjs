const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,out=path.join(dir,'delivery');fs.mkdirSync(out,{recursive:true});
const prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,'scene.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--allow-file-access-from-files','--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let ready=false;
for(let j=0;j<160;j++){await delay(150);if(await ev("window.readyToRender===true")){ready=true;break;}}if(!ready)throw Error('Renderer unavailable '+await ev('window.failReason'));

console.log(await ev(`(()=>{const win=document.querySelector('#field').contentWindow;return [226,287,335,432,624,1032].map(k=>{
 const cv=win.fieldFrame(k,1920,1,3),gl=cv.getContext('webgl2'),a=new Uint8Array(cv.width*cv.height*4);
 gl.readPixels(0,0,cv.width,cv.height,gl.RGBA,gl.UNSIGNED_BYTE,a);
 let status={};for(let i=0;i<a.length;i+=4)if(a[i])status[a[i]]=(status[a[i]]||0)+1;
 return [k,status];});})()`));
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});







