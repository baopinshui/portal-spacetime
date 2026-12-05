const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,prof=fs.mkdtempSync(path.join(dir,'chrome-')),prior=path.resolve(dir,'../../剪辑/场景模板/绿板桌面'),sourceDir=path.resolve(dir,'../mat-sign/hyper-gate'),file=path.join(dir,'desk.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<200;i++){if(await ev('!!window.portalEmbedding?.getStatus().total'))break;await delay(100)}
const source=n=>fs.readFileSync(path.join(sourceDir,n),'utf8');
await ev('window.releaseShader='+JSON.stringify(fs.readFileSync(path.join(prior,process.env.OPT_SHADER||'release-desk.frag'),'utf8')));
await ev(source('base.js')+source('common.js')+fs.readFileSync(path.join(prior,'bvh.js'),'utf8')+fs.readFileSync(path.join(dir,'optics.js'),'utf8')+fs.readFileSync(path.join(dir,'scene.js'),'utf8'));
const check=process.argv.includes('--check'),lo=Number(process.env.FIRST||0),hi=Number(process.env.LAST||2160);
const frames=check?[0,285,450,610,945,1210,1425,1535,1656,1657,1730,1831,1920,2063,2159]:Array.from({length:hi-lo},(_,i)=>lo+i);
const end=check?null:(enc=spawn(process.env.ORBIT_FF,['-loglevel','error','-y','-f','image2pipe','-framerate','60','-c:v','mjpeg','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','6','-preset','veryfast','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',path.join(dir,'part'+lo+'.mp4')],{windowsHide:true,stdio:['pipe','ignore','inherit']}),once(enc,'exit'));
let previousFrame=-1,buf;
for(const n of frames){let sourceFrame=n;
for(const [start,end] of [[653,745],[974,1049],[1183,1322],[1615,1656]])if(n>=start && n<=end)sourceFrame=start;
if(sourceFrame!==previousFrame){const value=await ev('drawNext('+sourceFrame+').toDataURL("image/jpeg",.98).split(",")[1]');buf=Buffer.from(value,'base64');previousFrame=sourceFrame;}if(check)fs.writeFileSync(path.join(dir,(process.env.OPT_DIAG||'sample')+n+'.jpg'),buf);else if(!enc.stdin.write(buf))await once(enc.stdin,'drain');if(n%300===0)console.log(n)}
if(enc){enc.stdin.end();if((await end)[0])throw Error('encoder')}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});










