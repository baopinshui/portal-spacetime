const fs=require("fs"),path=require("path"), {spawn}=require("child_process"), {pathToFileURL}=require('url'), {once}=require('events');
(async()=>{
const prof=path.join(__dirname,'view-profile'+Date.now()+Date.now());fs.mkdirSync(prof,{recursive:true});
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--no-sandbox','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});
try{
const wait=ms=>new Promise(res=>setTimeout(res,ms));let port;
for(let i=0;i<90&&!port;i++){await wait(120);try{port=+fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,queue=new Map(),ctx;
ws.onmessage=e=>{let m=JSON.parse(e.data);if(queue.has(m.id)){queue.get(m.id)(m.result);queue.delete(m.id)}else if(m.method==='Runtime.executionContextCreated')ctx=m.params.context.id;else if(m.method==='Runtime.exceptionThrown')console.log(JSON.stringify(m).slice(0,320))};
function send(method,params={}){return new Promise(r=>{queue.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}
await send('Runtime.enable');await send('Page.enable');
await send('Page.navigate',{url:pathToFileURL(path.join(__dirname,'inside-view.html')).href});await wait(630);
for(const [width,k] of [[736,52],[320,0],[620,72]]){
await send('Emulation.setDeviceMetricsOverride',{width,height:945,deviceScaleFactor:1,mobile:false});await wait(245);
let j=await send('Runtime.evaluate',{contextId:ctx,expression:"(()=>{const q=document.querySelector('#eqposition');q.value="+k+";q.dispatchEvent(new Event('input'));return [document.querySelector('#eqtime').innerText,document.querySelector('#eqturn').innerText,document.body.scrollWidth,document.body.scrollHeight]})()",returnByValue:true});console.log(String(JSON.stringify(j)).slice(0,275));await wait(250);
const cap=await send("Page.captureScreenshot",{format:"png",clip:{x:0,y:0,width,height:Math.min(940,j?.result?.value?.[3]||530),scale:1}});
fs.writeFileSync(path.join(__dirname,'test'+width+'.png'),Buffer.from(cap.data,'base64'));}
ws.close()
} finally{chrome.kill()}
})().catch(e=>{console.error(e);process.exit(1)})
