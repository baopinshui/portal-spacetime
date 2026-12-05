const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,prof=fs.mkdtempSync(path.join(dir,'chrome-')),html=fs.readFileSync('portal_realtime_v3_3.html','utf8'),file=path.join(dir,'scene.html');
const hook=`window.orbitFrame=(i)=>{cancelAnimationFrame(raf); studioExportSize=[1920,1080];resize(); const a=.36+2*Math.PI*i/717, target=[4,1,-10], delta=[12.8*Math.sin(a),6,12.8*Math.cos(a)];camera.reset({chart:0,pair:0,q:target.map((v,j)=>v+delta[j])},delta.map(x=>-x/Math.hypot(...delta)),[0,1,0]);camera.coordinateTime=i/60;camera.properTime=i/60;draw(null,true);return canvas.toDataURL('image/jpeg',0.98).split(',')[1]};`;
fs.writeFileSync(file,html.replace('syncParameters();syncCameraUI();initialize();',hook+'syncParameters();syncCameraUI();initialize();'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
enc=spawn(process.env.ORBIT_FF,['-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate','60','-c:v','mjpeg','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',path.join(dir,'orbit.mp4')],{windowsHide:true,stdio:['pipe','ignore','inherit']});let end=once(enc,'exit');for(let i=0;i<1617;i++){const buf=Buffer.from(await ev('window.orbitFrame('+i+')'),'base64');if(!(i%60)){fs.writeFileSync(path.join(dir,'f'+i+'.jpg'),buf);console.log(i,buf.length)}if(!enc.stdin.write(buf))await once(enc.stdin,'drain')}enc.stdin.end();if((await end)[0]!==0)throw Error('encoder');ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});



