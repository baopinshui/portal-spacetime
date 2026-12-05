const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,mode=process.argv[2],file=path.join(dir,mode+'.html'),prof=fs.mkdtempSync(path.join(dir,'chrome-'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
const data=JSON.parse(fs.readFileSync('tmp/chapter-five-orbit/delivery/audit.json','utf8'));data.base=JSON.parse(fs.readFileSync('tmp/single-rim/storyboard.json','utf8')).scene;
for(const name of ['fifth','fourth']){
 const conf=await ev('rimProbe('+JSON.stringify(data)+','+JSON.stringify(name)+')');fs.writeFileSync(path.join(dir,mode+'-'+name+'.json'),JSON.stringify(conf)); 
 for(const [what,dbg,ss,step,limit] of [['rgb',0,1,1,512],['status',5,1,1,512],['hit',60,1,1,512],['dir',3,1,1,512],['smallstep',0,1,.5,1024],['2x',0,2,1,512]]){
  fs.writeFileSync(path.join(dir,mode+'-'+name+'-'+what+'.png'),Buffer.from(await ev('rimImage('+[dbg,ss,step,limit].join(',')+')'),'base64'));
 }
 console.log(name,conf.settings.step,conf.width,conf.height);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});







