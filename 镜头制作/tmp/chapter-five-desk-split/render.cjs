const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const dir=__dirname,out=path.join(dir,'delivery');fs.mkdirSync(out,{recursive:true});
const prof=fs.mkdtempSync(path.join(dir,'chrome-')),file=path.join(out,'scene.html');
const template=path.resolve('剪辑/场景模板/绿板桌面/desk.html');
let html=fs.readFileSync(template,'utf8').replace(/\r\n/g,'\n');
function change(from,to){if(!html.includes(from))throw Error(from);html=html.replace(from,()=>to);}
change('  const casterEnd=data.length/12;',fs.readFileSync(path.join(dir,'models.js'),'utf8')+'\n  const casterEnd=data.length/12;');
// Use the finished physical mouth from the embedding-construction shot at morph=1.
const gateSource=fs.readFileSync(path.resolve(dir,'../hyper-gate/hyper.js'),'utf8');
const endOfProgram=gateSource.indexOf(' const az0=');
if(endOfProgram<0)throw Error('Could not find the original gate program');
const gateSetup=gateSource.slice(0,endOfProgram).replace('surfaceCanvas.width=1920','surfaceCanvas.width=960')
  .replace('gl_FragCoord.xy/vec2(1920.,1080.)','gl_FragCoord.xy/vec2(960.,1080.)');
const end=html.indexOf('</script>',html.indexOf('root.PortalPaperRender={frame:'));
if(end<0)throw Error('missing desk renderer');html=html.slice(0,end+9)+'<script>'+fs.readFileSync(path.join(dir,'frame.js'),'utf8').replace('/* ORIGINAL_EMBEDDING_GATE */',()=>gateSetup)+'</script></body></html>';
fs.writeFileSync(file,html);
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,900));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});let ready=false;
for(let j=0;j<160;j++){await delay(150);if(await ev("typeof drawDeskDoors==='function'")){ready=true;break;}}if(!ready)throw Error('Desk renderer unavailable');
const option=process.argv.find(x=>x.startsWith('--frames='));
const frames=option?option.slice(9).split(',').map(Number):Array.from({length:151},(_,i)=>140+i);
for(const i of frames){const f=path.join(out,'f'+String(i).padStart(4,'0')+'.jpg');
 if(process.argv.includes('--resume')&&fs.existsSync(f))continue;
 fs.writeFileSync(f,Buffer.from(await ev('drawDeskDoors('+i+')'),'base64'));if(i%100===0)console.log('frame',i);
}
ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});







