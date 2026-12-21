const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=path.resolve(__dirname,'../bound-fractal'),out=path.join(dir,'../editorial1129/bound-fractal');fs.mkdirSync(out,{recursive:true});const prof=fs.mkdtempSync(path.join(dir,'chrome-')),html=fs.readFileSync('portal_realtime_v3_3.html','utf8'),file=path.join(out,'scene.html');
const hook=[path.join(dir,'../cone-development/patch.js'),path.join(dir,'surface.js'),path.join(dir,'orbit.js')].map(f=>fs.readFileSync(f,'utf8')).join('\n');
fs.writeFileSync(file,html.replace('const label=p[1]>0;', 'const label=p[1]>0;const ball=(!label && ((i===0 && p[0]>0)||(i===1 && p[0]<0)))?(window.ballSize??1):1;if(ball===0)continue;').replace('[.095*S,.095*S,.095*S]','[.095*S*ball,.095*S*ball,.095*S*ball]').replace('syncParameters();syncCameraUI();initialize();',hook+'syncParameters();syncCameraUI();initialize();'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
const info=await ev('startOrbit('+fs.readFileSync('tmp/single-rim/storyboard.json','utf8')+')');console.log(info);
const check=process.argv.includes('--check'),frames=check?[0,18,38,56,78,94,118,152,179,201,232,263,304,365,425,489]:Array.from({length:info.frames},(_,i)=>i);
if(process.argv.includes('--scout')){frames.length=0;frames.push(...Array.from({length:36},(_,i)=>i));}
const notes=[];
for(const i of frames){
 const fname=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');
 if(!check&&!process.argv.includes('--scout')&&fs.existsSync(fname))continue;
 const buf=Buffer.from(await ev((process.argv.includes('--scout')?'window.scout(':'window.orbitFrame(')+i+')'),'base64');
 fs.writeFileSync(fname,buf);
 if(check||process.argv.includes('--scout')||i%60===0)notes.push(await ev('frameDiagnostics'));
 if(i%200===0)console.log(i);
}
fs.writeFileSync(path.join(out,check?'preview-data.json':'data.json'),JSON.stringify(notes));
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});



