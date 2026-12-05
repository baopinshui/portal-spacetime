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

const option=process.argv.find(x=>x.startsWith('--frames='));
const frames=option?option.slice(9).split(',').map(Number):Array.from({length:1033},(_,i)=>i);
for(const i of frames){const f=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');
 if(process.argv.includes('--resume')&&fs.existsSync(f))continue;
 const twin=i-384;
 if(i>=820 && i<=974 && fs.existsSync(path.join(out,'f'+String(twin).padStart(4,'0')+'.jpg'))){
   fs.copyFileSync(path.join(out,'f'+String(twin).padStart(4,'0')+'.jpg'),f);continue;
 }
 fs.writeFileSync(f,Buffer.from(await ev('shotFrame('+i+')'),'base64'));if(i%100===0)console.log('frame',i);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});







