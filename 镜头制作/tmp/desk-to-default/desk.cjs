const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,prof=fs.mkdtempSync(path.join(dir,'chrome-')),prior=path.resolve(dir,'../../剪辑/场景模板/绿板桌面'),sourceDir=path.resolve(dir,'../mat-sign/hyper-gate'),file=path.join(prior,'desk.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<200;i++){if(await ev('!!window.portalEmbedding?.getStatus().total'))break;await delay(100)}
const source=n=>fs.readFileSync(path.join(sourceDir,n),'utf8');
await ev('window.releaseShader='+JSON.stringify(fs.readFileSync(path.join(prior,process.env.OPT_SHADER||'release-desk.frag'),'utf8')));
await ev(source('base.js')+source('common.js')+fs.readFileSync(path.join(prior,'bvh.js'),'utf8')+fs.readFileSync(path.join(dir,'../gate-sliders/optics.js'),'utf8')+'const defaultPair='+fs.readFileSync(path.join(dir,'pair.json'),'utf8')+';'+fs.readFileSync(path.join(dir,'camera.js'),'utf8')+fs.readFileSync(path.join(dir,'match.js'),'utf8'));
const check=process.argv.includes('--check');
for(const n of (check?[0,75,155,225,300,355]:Array.from({length:371},(_,i)=>i))){
 const buf=Buffer.from(await ev('drawMatch('+n+').toDataURL("image/jpeg",.98).split(",")[1]'),'base64');
 fs.writeFileSync(path.join(dir,'d'+n+'.jpg'),buf);if(n%100===0)console.log(n);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});










