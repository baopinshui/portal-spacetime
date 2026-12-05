const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,'desk.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<200;i++){if(await ev('!!window.portalEmbedding?.getStatus().total'))break;await delay(100)}
await ev(fs.readFileSync(path.join(dir,'scene.js'),'utf8'));
const titleData=fs.readFileSync(path.join(dir,'../desk-descend-close/title.png')).toString('base64');
await ev('new Promise((resolve,reject)=>{window.card=new Image();card.onload=()=>resolve(true);card.onerror=reject;card.src="data:image/png;base64,'+titleData+'"})');
const check=process.argv.includes('--check'),intro=process.argv.includes('--intro');
const frames=check?[-716,-675,-405,-185,-1,0,350,800,1450,2375,2490,2860]:Array.from({length:intro?716:2901},(_,n)=>intro?n-716:n);
const end=check?null:(enc=spawn(process.env.ORBIT_FF,['-loglevel','error','-y','-f','image2pipe','-framerate','60','-c:v','mjpeg','-i','pipe:0','-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-c:v','libx264','-threads','6','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',path.join(dir,intro?'intro.mp4':'properties.mp4')],{windowsHide:true,stdio:['pipe','ignore','inherit']}),once(enc,'exit'));
for(const n of frames){const value=await ev('drawProperties('+n+').toDataURL("image/jpeg",.965).split(",")[1]');const buf=Buffer.from(value,'base64');if(check)fs.writeFileSync(path.join(dir,'sample'+n+'.jpg'),buf);else if(!enc.stdin.write(buf))await once(enc.stdin,'drain');if(n%300===0)console.log(n)}
if(enc){enc.stdin.end();if((await end)[0])throw Error('encoder')}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});








