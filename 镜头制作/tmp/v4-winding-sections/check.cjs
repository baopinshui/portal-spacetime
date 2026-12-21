const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),{spawn}=require('node:child_process'),{once}=require('node:events'),{pathToFileURL}=require('node:url');
const w=__dirname,project=path.resolve(w,'../..'),fragment='C:/Users/bcy00/.codex/visualizations/2026/12/03/01a23a3d-6e96-7172-877a-61a0db5887fb/v4-winding-sections.html';
const delay=ms=>new Promise(r=>setTimeout(r,ms));
async function run(){
 const profile=fs.mkdtempSync(path.join(os.tmpdir(),'v4-winding-check-'));
 const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--no-sandbox','--use-angle=vulkan','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:'ignore'});
 try{
  let port;for(let i=0;i<80&&!port;i++){await delay(120);try{port=+fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
  const tabs=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(tabs.find(t=>t.type==='page').webSocketDebuggerUrl);await once(ws,'open');
  const pending=new Map(),contexts=new Set(),errors=[];let id=0,ctx;
  ws.onmessage=e=>{const v=JSON.parse(e.data);
    if(v.method==='Target.attachedToTarget')send('Runtime.enable',{},v.params.sessionId);
    if(v.method==='Runtime.executionContextCreated')contexts.add(JSON.stringify([v.params.context.id,v.sessionId]));
    if(v.method==='Runtime.exceptionThrown')errors.push(v.params.exceptionDetails.exception?.description||v.params.exceptionDetails.text);
    const resolver=pending.get(v.id);if(resolver){resolver(v);pending.delete(v.id);}
  };
  const send=(method,params={},sessionId)=>new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params,sessionId}));});
  async function evalAt(expression,key=ctx){const [contextId,session]=JSON.parse(key);const r=await send('Runtime.evaluate',{expression,contextId,returnByValue:true,awaitPromise:true},session||undefined);if(r.error||r.result?.exceptionDetails)throw Error(JSON.stringify(r).slice(0,1200));return r.result.result.value;}
  await send('Runtime.enable');await send('Page.enable');await send('Target.setAutoAttach',{autoAttach:true,waitForDebuggerOnStart:false,flatten:true});await send('Emulation.setDeviceMetricsOverride',{width:986,height:600,deviceScaleFactor:1,mobile:false});
  await send('Page.navigate',{url:pathToFileURL(path.join(w,'preview.html')).href});
  for(let i=0;i<80&&!ctx;i++){await delay(150);for(const c of contexts){try{if(await evalAt('!!document.querySelector("#v4-winding-sections canvas")',c)){ctx=c;break}}catch{}}}
  if(!ctx)throw Error('No preview iframe');
  await delay(550);
  const status=await evalAt('document.querySelector("[data-status]").textContent');if(status)throw Error(status);
  async function capture(name){await delay(120);const r=await send('Page.captureScreenshot',{format:'png'});fs.writeFileSync(path.join(w,name+'.png'),Buffer.from(r.result.data,'base64'));}
  await capture('two-turns');
  const vertex=fs.readFileSync(fragment,'utf8').split('const vert=`')[1].split('`;')[0];
  const model=fs.readFileSync(path.join(project,'dynamic-lab/model.js'),'utf8');
  if(!fs.readFileSync(path.join(project,'portal_realtime_dynamic_v4.html'),'utf8').includes(model.trim()))throw Error('v4 source mismatch');
  const script=fs.readFileSync(path.join(w,'gpu-test.js'),'utf8');
  console.log(await evalAt(model+'\n;('+script+')('+JSON.stringify(vertex)+')'));
  await evalAt("let range=document.querySelector('[data-turn]'), select=document.querySelector('[data-mode]');range.value=1;range.oninput();select.value='material';select.onchange();");
  await capture('one-turn-material');
  const old=await evalAt("document.querySelector('canvas').toDataURL()");
  await evalAt("range.value=0;range.oninput();document.querySelector('[data-play]').click()");
  await delay(460);await evalAt("document.querySelector('[data-play]').click()");
  if(!(await evalAt('+range.value>0'))||old===await evalAt("document.querySelector('canvas').toDataURL()"))throw Error('Controls did not update');
  await send('Emulation.setDeviceMetricsOverride',{width:360,height:820,deviceScaleFactor:1,mobile:false});await delay(170);
  console.log('mobile',await evalAt("({page:document.documentElement.clientWidth,content:document.documentElement.scrollWidth,canvas:document.querySelector('canvas').getBoundingClientRect().width})"));
  if(errors.length)throw Error(errors.join('; '));
  ws.close();
 }finally{chrome.kill();}
}
run().catch(e=>{console.error(e);process.exitCode=1;});
