const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,out=path.join(dir,'delivery');fs.mkdirSync(out,{recursive:true});const prof=fs.mkdtempSync(path.join(dir,'chrome-')),html=fs.readFileSync('portal_realtime_v3_3.html','utf8'),file=path.join(out,'scene.html');
const hook=fs.readFileSync(path.join(dir,'patch.js'),'utf8')+'\n'+fs.readFileSync(path.join(dir,'orbit.js'),'utf8');
fs.writeFileSync(file,html.replace('const label=p[1]>0;', 'const label=p[1]>0;const ball=(!label && ((i===0 && p[0]>0)||(i===1 && p[0]<0)))?(window.ballSize??1):1;if(ball===0)continue;').replace('[.095*S,.095*S,.095*S]','[.095*S*ball,.095*S*ball,.095*S*ball]').replace('syncParameters();syncCameraUI();initialize();',hook+'syncParameters();syncCameraUI();initialize();'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
await ev("window.rayDesk=document.createElement('iframe');rayDesk.style.display='none';document.body.appendChild(rayDesk);rayDesk.srcdoc="+JSON.stringify(fs.readFileSync(path.join(dir,'desk.html'),'utf8'))+";true");
for(let i=0;i<200;i++){if(await ev('!!rayDesk.contentWindow.portalEmbedding?.getStatus().total'))break;await delay(100)}
await ev('rayDesk.contentWindow.eval('+JSON.stringify(fs.readFileSync(path.join(dir,'desk.js'),'utf8'))+');rayDesk.contentWindow.installDiameterDesk({R:2,a:.3,h:.12},3);true');
const info=await ev('startOrbit('+fs.readFileSync('tmp/single-rim/storyboard.json','utf8')+')');console.log(info);
const check=process.argv.includes('--check'),frames=check?[0,12,24,35,44,54,66,83,105,126,144,163,185,222,251,275,298,319,338,368,405,454,540,670,741]:Array.from({length:info.frames},(_,i)=>i);
const notes=[];
for(const i of frames){
 const fname=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');
 if(process.argv.includes('--camera') && (i<67 || i>=341))continue;if(!check && !process.argv.includes('--camera') && fs.existsSync(fname))continue;
 const buf=Buffer.from(await ev('window.orbitFrame('+i+')'),'base64');
 fs.writeFileSync(fname,buf);
 if(check||i%60===0)notes.push(await ev('frameDiagnostics'));
 if(i%200===0)console.log(i);
}
fs.writeFileSync(path.join(out,check?'preview-data.json':'data.json'),JSON.stringify(notes));
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});




