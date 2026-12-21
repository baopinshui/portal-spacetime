const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const wave=process.argv.includes('--wave'),pair=wave||process.argv.includes('--pair');
const pairDir=path.resolve(__dirname,'../chapter-seven-desk-pair');
const dir=wave?path.resolve(__dirname,'../chapter-seven-red-wave'):pair?pairDir:__dirname,cache=dir,prof=fs.mkdtempSync(path.join(cache,'chrome-')),file=path.resolve(dir,'../chapter-six-axis-flight/desk.html');
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});for(let i=0;i<200;i++){if(await ev('!!window.portalEmbedding?.getStatus().total'))break;await delay(100)}
if(!pair){
const previous=fs.readFileSync(path.resolve(dir,'../chapter-six-paper-offaxis/shot.js'),'utf8');
const nib=previous.slice(previous.indexOf('  function line('),previous.indexOf('  function gate('));
const pen='(ctx)=>{const at=(p,d,s)=>[p[0]+d[0]*s,p[1]+d[1]*s];'+nib+';return {line,head}}';
const prev=path.resolve(dir,'../chapter-seven-tidal-paper');
const formulas=fs.readFileSync(path.join(prev,'derivation-ink.json'),'utf8');
const geometry=fs.readFileSync(path.join(prev,'section.json'),'utf8');
let old=fs.readFileSync(path.join(prev,'shot.js'),'utf8');
old=old.replace("canvas.getContext('2d',{alpha:false})","canvas.getContext('2d',{alpha:true})");
old=old.replace('    camera(k);','    canvas.width=1536;canvas.height=1728;const px=1536/900;ctx.setTransform(px,0,0,px,-150*px,106.25*px);');
old=old.replace("canvas.toDataURL('image/jpeg',.982).split(',')[1]","canvas.toDataURL('image/png')");
await ev(old+';setupPaper('+geometry+','+pen+','+formulas+')');
await ev("window.oldSheetInk=tidalPaperFrame(833)");
}
let shader=fs.readFileSync(path.join(__dirname,'gel.frag'),'utf8');
let waveLength=0;
if(pair){
  let bodies=fs.readFileSync(path.join(pairDir,'pair.frag'),'utf8');
  if(wave)bodies=bodies.replace('void main(){','void originalPair(){')+'\n'+fs.readFileSync(path.join(dir,'section.frag'),'utf8');
  shader=shader.replace('#version 300 es','#version 300 es\n#define MATERIAL_PAIR'+(wave?'\n#define RED_STONE':''))+'\n'+bodies;
  const assets=require('child_process').execFileSync('python',['-X','utf8',path.join(pairDir,'vanilla.py'),...(wave?['--sandstone']:[])],{encoding:'utf8'});
  await ev('window.pairAssets='+assets);
  await ev(fs.readFileSync(path.join(pairDir,'pair.js'),'utf8'));
  if(wave){
    const config=JSON.parse(fs.readFileSync(path.join(dir,'physics.json'),'utf8'));
    waveLength=config.count;
    await ev('window.waveConfig='+JSON.stringify(config));
    await ev("window.waveData=Uint8Array.from(atob('"+fs.readFileSync(path.join(dir,'fields.bin')).toString('base64')+"'),c=>c.charCodeAt(0))");
    const motion=fs.readFileSync(path.join(dir,'gel-displacements.bin'));
    if(motion.length!==4*3*256*config.volume.texRows*(config.count-config.replay))throw Error('Incomplete gel displacement data');
    await ev("window.gelMotion=new Float32Array(Uint8Array.from(atob('"+motion.toString('base64')+"'),c=>c.charCodeAt(0)).buffer)");
    await ev(fs.readFileSync(path.join(dir,'material-mesh.js'),'utf8'));
    await ev(fs.readFileSync(path.join(dir,'wave.js'),'utf8'));
  }
}
await ev(fs.readFileSync(path.join(__dirname,'shot.js'),'utf8')+';setupGel('+JSON.stringify(shader)+(pair?',null,84,pairFrame)':',window.oldSheetInk,393)'));
const tail=process.argv.find(a=>a.startsWith('--desk-tail='));
if(tail&&!wave)throw Error('The settled desk shot requires the wave scene');
const scout=process.argv.includes('--scout'),out=tail?path.resolve(tail.slice(12)):path.join(dir,scout?'scout':'frames');fs.mkdirSync(out,{recursive:true});
const frames=wave?(scout?[0,42,83,84,115,153,195,250,300,320,350,380,415,455,495,535,570,625,660,700,waveLength+83]:Array.from({length:84+waveLength},(_,i)=>i)):(scout?(pair?[0,5,16,31,43,61,74,83]:[0,16,32,51,68,83,90,105,115,131,150,170,195,232,315,392]):Array.from({length:pair?84:393},(_,i)=>i));
const firstFrame=Number(process.argv.find(a=>a.startsWith('--from='))?.slice(7)??0);
for(const k of (tail?Array.from({length:60},(_,i)=>i):frames.filter(k=>k>=firstFrame))){
 const u=(k+1)/60;
 const cameraFrame=waveLength-1+60*(u-u**3+.5*u**4);
 const shot=tail?'deskWaveFrame('+(waveLength-1)+','+cameraFrame+')':wave&&k>=84?'deskWaveFrame('+(k-84)+')':'gelFrame('+(pair?393+k:k)+')';
 const raw=await ev(shot);fs.writeFileSync(path.join(out,'f'+String(k).padStart(4,'0')+'.jpg'),Buffer.from(raw,'base64'));
 if(k%60===0)console.log(k);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});




