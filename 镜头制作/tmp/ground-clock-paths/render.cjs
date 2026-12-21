const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,out=path.join(dir,process.argv.includes('--scout')?'scout':'delivery');fs.mkdirSync(out,{recursive:true});const prof=fs.mkdtempSync(path.join(dir,'chrome-')),html=require('../four-clocks/integer-dial.cjs')(fs.readFileSync('portal_realtime_v3_3.html','utf8')),file=path.join(out,'scene.html');
const hook=fs.readFileSync(path.join(dir,'shot.js'),'utf8');
const finalColor='outColor=vec4(uDebug==0&&done&&!singular&&!unresolvedMouth&&!failed?displayCurve(displayRGB):displayRGB,1.);';
const classifier=`
 bool traversed=events>0;
 if(uFilm.z>.5){
   outColor=vec4(filmClock==1?(traversed?vec3(0.,0.,1.):vec3(1.,0.,0.)):filmClock==2?(traversed?vec3(1.,0.,1.):vec3(0.,1.,0.)):vec3(0.),1.);
 }else{
   bool chosen=uFilm.y<.5?(filmClock!=0&&!traversed):((filmClock==2&&!traversed)||(filmClock==1&&traversed));
   outColor.rgb*=chosen?1.:1.-uFilm.x;
 }`;
fs.writeFileSync(file,html.replaceAll('uniform float uTanHalfFov,uStep','uniform vec3 uFilm; int filmClock=0; uniform float uTanHalfFov,uStep')
.replaceAll('if(shape==0)base=clockColor','if(shape==0 && abs(obj(row,5).x-.70)<.01)filmClock=obj(row,0).y>0.?1:2; if(shape==0)base=clockColor')
.replaceAll(finalColor,finalColor+classifier)
.replace("uniform('uFogDistance','uniform1f',settings.fogDistance);","uniform('uFilm','uniform3fv',window.clockLight||[0,0,0]);uniform('uFogDistance','uniform1f',settings.fogDistance);")
.replace('syncParameters();syncCameraUI();initialize();',()=>hook+'\nsyncParameters();syncCameraUI();initialize();'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let state;for(let i=0;i<240;i++){await delay(500);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break}console.log('ready',state?.ready,state?.renderer,state?.stage);if(!state?.ready)throw Error(JSON.stringify(state));
const scene=JSON.parse(fs.readFileSync('tmp/single-rim/storyboard.json','utf8')).scene;
const sprite='data:image/png;base64,'+fs.readFileSync(path.join(dir,'equation.png')).toString('base64');
const info=await ev('startReturn('+JSON.stringify(scene)+','+JSON.stringify(sprite)+')');
console.log(info);
if(process.argv.includes('--survey')){
  const groups=await ev('survey([-.4,.5,1.4,2.3,3.2,4.1,5],[.4,1,1.6,2.2,2.8,3.4],[-1.8,-2.5,-3.2,-3.9,-4.6,-5.3],78,560)');
  fs.writeFileSync(path.join(dir,'survey.json'),JSON.stringify(groups));
}else if(process.argv.includes('--photos')){
  const poses=JSON.parse(fs.readFileSync(path.join(dir,'candidates.json'),'utf8'));
  for(let i=0;i<poses.length;i++){const {eye,aim,fov}=poses[i];fs.writeFileSync(path.join(dir,'p'+i+'.jpg'),Buffer.from(await ev('photo('+JSON.stringify(eye)+','+JSON.stringify(aim)+',560,'+fov+')'),'base64'));}
}else{
 const frames=process.argv.includes('--check')?[0,40,310,359,389,425,463,505,700,1032]:Array.from({length:info.frames},(_,i)=>i);
 for(const i of frames){const f=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');fs.writeFileSync(f,Buffer.from(await ev('returnFrame('+i+')'),'base64'));if(i%180===0)console.log(i);}
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});




