const fs=require("fs"),path=require("path"), {spawn}=require("child_process"), {pathToFileURL}=require('url'), {once}=require('events');
(async()=>{
const prof=path.join(__dirname,'view-profile'+Date.now()+Date.now()+Date.now());fs.mkdirSync(prof,{recursive:true});
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-gpu','--no-sandbox','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});
try{
const wait=ms=>new Promise(res=>setTimeout(res,ms));let port;
for(let i=0;i<90&&!port;i++){await wait(120);try{port=+fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,queue=new Map(),ctx;
ws.onmessage=e=>{let m=JSON.parse(e.data);if(queue.has(m.id)){queue.get(m.id)(m.result);queue.delete(m.id)}else if(m.method==='Runtime.executionContextCreated')ctx=m.params.context.id;else if(m.method==='Runtime.exceptionThrown')console.log(JSON.stringify(m).slice(0,320))};
function send(method,params={}){return new Promise(r=>{queue.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}
await send('Runtime.enable');await send('Page.enable');
await send('Page.navigate',{url:pathToFileURL(path.join(__dirname,'inside-view.html')).href});await wait(630);
for(const [width,k] of [[736,834.23],[320,838],[620,842],[518,833.91]]){
await send('Emulation.setDeviceMetricsOverride',{width,height:945,deviceScaleFactor:1,mobile:false});await wait(245);
let j=await send('Runtime.evaluate',{contextId:ctx,expression:"(()=>{const q=document.querySelector('#eqTslide');q.value="+k+";q.dispatchEvent(new Event('input'));return [document.querySelector('#eqTcount').innerText,document.querySelector('#eqTnow').innerText,document.body.scrollWidth,document.body.scrollHeight]})()",returnByValue:true});console.log(String(JSON.stringify(j)).slice(0,275));await wait(250);
const cap=await send("Page.captureScreenshot",{format:"png",clip:{x:0,y:0,width,height:Math.min(940,j?.result?.value?.[3]||530),scale:1}});
fs.writeFileSync(path.join(__dirname,'test'+width+'.png'),Buffer.from(cap.data,'base64'));}
let test=await send("Runtime.evaluate",{contextId:ctx,awaitPromise:true,returnByValue:true,expression:"(async()=>{const text=id=>document.getElementById(id).textContent,btn=document.getElementById('eqTplay');let a=[];for(const item of document.querySelectorAll('.events button')){item.click();a.push([text('eqTnow'),text('eqTcount')])}btn.click();await new Promise(r=>setTimeout(r,300));btn.click();return [a,text('eqTnow'),btn.textContent]})()"});console.log(JSON.stringify(test).slice(0,400));ws.close()
} finally{chrome.kill()}
})().catch(e=>{console.error(e);process.exit(1)})
