const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,kind=process.argv.includes('--background')?'background':'front',out=path.join(dir,kind);fs.mkdirSync(out,{recursive:true});const prof=fs.mkdtempSync(path.join(dir,'chrome-')),html=require('../four-clocks/integer-dial.cjs')(fs.readFileSync('portal_realtime_v3_3.html','utf8')),file=path.join(out,'scene.html');
const hook=fs.readFileSync(path.join(dir,kind+'.js'),'utf8');
fs.writeFileSync(file,html.replace("throw Error('物体的有限体积","throw Error(object.id+' mouth '+m+' 物体的有限体积").replace('  function renderViews(record,main,local){','  window.filmRenderViews=renderViews;\n  function renderViews(record,main,local){').replace('syncParameters();syncCameraUI();initialize();',()=>hook+'\nsyncParameters();syncCameraUI();initialize();'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
const scene=JSON.parse(fs.readFileSync('tmp/single-rim/storyboard.json','utf8')).scene;
const assets=kind==='front'?['outside','face','rim','mark'].map(x=>'data:image/png;base64,'+fs.readFileSync(path.join(dir,x+'.png')).toString('base64')):[];
const info=await ev('startReturn('+JSON.stringify(scene)+','+JSON.stringify(assets)+')');
console.log(info);
if(!process.argv.includes('--probe')){
const samples=kind==='front'?[0,50,175,342,440,530,600,675,730,800,865,920,962]:[0,60,900,980,1100,1241];
const frames=process.argv.includes('--check')?samples:Array.from({length:info.frames},(_,i)=>i);
for(const i of frames){let f=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');if(process.argv.includes('--resume')&&fs.existsSync(f))continue;fs.writeFileSync(f,Buffer.from(await ev('returnFrame('+i+')'),'base64'));if(i%120===0)console.log(i);}
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});




