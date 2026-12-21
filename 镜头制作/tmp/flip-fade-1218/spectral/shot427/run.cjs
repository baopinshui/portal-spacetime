const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const mode=process.argv[2],dir=__dirname,out=path.join(dir,mode);fs.mkdirSync(out,{recursive:true});
const prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(dir,'master.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--allow-file-access-from-files','--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,3500));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});
let state;
for(let j=0;j<900;j++){await delay(250);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break;}
if(!state?.ready)throw Error('Native renderer '+JSON.stringify(state));
const audit=await ev('beginCompound('+JSON.stringify(process.argv.includes('--quarter')?480:process.argv.includes('--half')?960:1920)+','+JSON.stringify(mode==='probe')+')');
fs.writeFileSync(path.join(out,'scene.json'),JSON.stringify(audit,null,2));
const range=(a,b)=>Array.from({length:b-a},(_,i)=>a+i);
const option=process.argv.find(x=>x.startsWith('--frames='));
await ev('window.viewYaw='+Number((process.argv.find(x=>x.startsWith('--yaw='))||'--yaw=-52').slice(6)));

 const args=["C:\\Users\\bcy00\\AppData\\Local\\Microsoft\\WinGet\\Packages\\yt-dlp.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\\ffmpeg-N-123778-g3b55818764-win64-gpl\\bin\\ffmpeg.exe", "-v", "error", "-nostdin", "-y", "-xerror", "-threads", "3", "-f", "image2pipe", "-vcodec", "png", "-framerate", "60", "-i", "pipe:0", "-an", "-filter_threads", "2", "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-threads", "6", "-crf", "11", "-g", "60", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", "D:\\\u4f20\u9001\u95e8\\tmp\\flip-fade-1218\\spectral\\427.part.mp4"];
 enc=spawn(args[0],args.slice(1),{windowsHide:true,stdio:['pipe','ignore','inherit']});
 const finished=once(enc,'exit'),t=Date.now(),first=0,last=first+1372;
 for(let k=first;k<last;k++){
   const buf=Buffer.from(await ev('compoundFrame('+k+')'),'base64');
   if(!enc.stdin.write(buf))await once(enc.stdin,'drain');
   if((k-first)%60===0||[576,814,1277,last-1,first+1].includes(k)){
     console.log(427,k-first+1,last-first,(Date.now()-t)*.001);
     const file=path.join(out,'sample'+k);
     fs.writeFileSync(file+'.png',buf);
     fs.writeFileSync(file+'-status.png',Buffer.from(await ev('compoundFrame('+k+',5)'),'base64'));
   }
 }
 enc.stdin.end();if((await finished)[0]!==0)throw Error('encoding failed');enc=null;ws.close();
 }finally{chrome.kill();enc?.kill()}
 })().catch(e=>{console.error(e);process.exit(1)});