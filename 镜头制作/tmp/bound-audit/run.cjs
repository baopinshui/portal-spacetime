const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,out=path.join(dir,'audit');fs.mkdirSync(out,{recursive:true});const prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(out,'scene.html');
let html=fs.readFileSync(path.join(dir,'../cone-readability/delivery/scene.html'),'utf8');
function edit(a,b){if(!html.includes(a))throw Error(a);html=html.replace(a,b);}
edit('clamp(settings.budget|0,1,4096)','clamp(settings.budget|0,1,32768)');
edit('const desk=rayDesk.contentWindow;', 'const desk={};');
edit('  let seedRays;', '  window.closedAudit=()=>{const k={chart:1,pair:0,q:[0,0,0]},v=[1,0,0];return [1,10].map(n=>geometry.advance(k,v,n*period));}; let seedRays;');
const begin=html.indexOf('    const b=n-252, nextA='),end=html.indexOf('  return {R,frames};',begin);
html=html.slice(0,begin)+fs.readFileSync(path.join(dir,'measure.js'),'utf8')+html.slice(end);
fs.writeFileSync(file,html);
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
const info=await ev('startOrbit('+fs.readFileSync('tmp/single-rim/storyboard.json','utf8')+')');
const closed=await ev('closedAudit()');console.log('closed',closed.map(v=>[v.ok,v.state,v.dir,v.remaining]));
fs.writeFileSync(path.join(out,'closure.json'),JSON.stringify(closed));
const frames=process.argv.slice(2).map(Number);
for(const n of frames){
 const val=await ev('orbitFrame('+n+')');
 fs.writeFileSync(path.join(out,'f'+n+'.json'),JSON.stringify(val));
 for(const b of val.budgets){
  const data=await ev('window.auditPic('+b+')');
  fs.writeFileSync(path.join(out,'f'+n+'-'+b+'.png'),Buffer.from(data,'base64'));
 }
 console.log(n,JSON.stringify(val.hist));
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});




