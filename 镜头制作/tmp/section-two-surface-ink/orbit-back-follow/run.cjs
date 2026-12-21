const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{const out=__dirname,mode=3,file=path.join(out,'scene.html'),prof=fs.mkdtempSync(path.join(os.tmpdir(),'paper-ink-'));
 const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
await ev("window.rayDesk=document.createElement('iframe');rayDesk.style.display='none';document.body.appendChild(rayDesk);rayDesk.srcdoc="+JSON.stringify(fs.readFileSync(path.join(out,'desk.html'),'utf8'))+";true");
for(let i=0;i<200;i++){if(await ev('!!rayDesk.contentWindow.portalEmbedding?.getStatus().total'))break;await delay(100)}
await ev('rayDesk.contentWindow.eval('+JSON.stringify(fs.readFileSync(path.join(out,'desk.js'),'utf8'))+');rayDesk.contentWindow.installDiameterDesk({R:2,a:.3,h:.12},3);true');
const info=await ev('startOrbit('+fs.readFileSync('tmp/single-rim/storyboard.json','utf8')+')');console.log(info);

 await ev("rayDesk.contentWindow.eval("+JSON.stringify("(function(){"+fs.readFileSync(path.join(out,'../patch-capture.js'),'utf8')+"})()")+");true");
 await ev("window.panelOffset=960;const drawPanel=CanvasRenderingContext2D.prototype.drawImage;CanvasRenderingContext2D.prototype.drawImage=function(...args){if(args[0]===rayDesk.contentWindow.lastPanel)window.panelOffset=args[1];return drawPanel.apply(this,args)};true");
 const frames=process.argv.length>2?process.argv.slice(2).map(Number):Array.from({length:758-0+1},(_,i)=>0+i);
 for(const n of frames){let stem=path.join(out,'ink-final',String(n).padStart(4,'0'));
 if(fs.existsSync(stem+'.json'))continue;
 let result=await ev('rayDesk.contentWindow.diff=null;(window.diameterFrame||window.orbitFrame)('+n+');({offset:panelOffset,diff:rayDesk.contentWindow.diff,stamp:rayDesk.contentWindow.receiverStamp})');
 if(result.diff){fs.writeFileSync(stem+'.png',Buffer.from(result.diff.png,'base64'));delete result.diff.png;}
 fs.writeFileSync(stem+'.json',JSON.stringify(result));if(n%100===0||frames.length<10)console.log(n,JSON.stringify(result));}
 ws.close();
 }finally{chrome.kill();}
 })().catch(e=>{console.error(e);process.exit(1)});
 