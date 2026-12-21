const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,out=path.join(dir,'delivery');fs.mkdirSync(out,{recursive:true});
const prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,'scene.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://127.0.0.1:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let ready=false;
for(let j=0;j<160;j++){await delay(150);if(await ev("typeof renderFrame==='function' && !!window.PortalPaperRender")){ready=true;break;}}if(!ready)throw Error('Desk renderer unavailable');

const scout=process.argv.includes('--scout'),folder=scout?path.join(dir,'preview'):path.join(dir,'field');
fs.mkdirSync(folder,{recursive:true});
const ks=scout?[0,75,123,162,190,220,250,275,300,324,348,374,401,445,490,545,610,713]:Array.from({length:68},(_,k)=>k+508);
let t=Date.now();
for(const k of ks){
 const file=path.join(folder,k+'.jpg');
 if(!scout&&fs.existsSync(file)&&fs.existsSync(file+'.json'))continue;
 const frame=await ev('renderFrame('+k+','+(scout?960:1920)+')');
 const data=Buffer.from(frame.image,'base64');
 delete frame.image;
 fs.writeFileSync(file,data);fs.writeFileSync(file+'.json',JSON.stringify(frame));
 if(k%50===0||k===743)console.log(k,(Date.now()-t)/1000,data.length);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});
