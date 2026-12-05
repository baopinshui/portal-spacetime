const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');
const { once } = require('events');
const { spawn } = require('child_process');
const work = __dirname;
const original = path.resolve(work, '../classic-sweep-pillar');
const marks = fs.readFileSync(path.resolve(work, '../momentum-replay/shot.js'), 'utf8');
const marker = marks.match(/  function marker\(kind,amount\)\{[\s\S]+?\n  \}/)[0];
const folder = type => path.join(work, type);
for (const type of ['picture', 'mark']) fs.mkdirSync(folder(type), {recursive:true});
const write = (type,n,ext,data) => fs.writeFileSync(path.join(folder(type), 'f'+String(n).padStart(3,'0')+ext), Buffer.from(data,'base64'));
const delay = ms => new Promise(resolve => setTimeout(resolve,ms));
async function main(){
  const profile = fs.mkdtempSync(path.join(work, 'chrome-'));
  const proc = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',
    ['--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],
    {windowsHide:true,stdio:'ignore'});
  let ws;
  try {
    const portFile=path.join(profile,'DevToolsActivePort');
    for(let i=0;i<120&&!fs.existsSync(portFile);i++)await delay(100);
    const port=fs.readFileSync(portFile,'utf8').split(/\r?\n/)[0];
    const pages=await(await fetch('http://localhost:'+port+'/json/list')).json();
    ws=new WebSocket(pages.find(page=>page.type==='page').webSocketDebuggerUrl);await once(ws,'open');
    let id=0;const pending=new Map();
    ws.onmessage=e=>{const m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}};
    function send(method,params){return new Promise(resolve=>{pending.set(++id,resolve);ws.send(JSON.stringify({id,method,params}));});}
    async function ev(expression){
      const m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
      if(m.error||m.result.exceptionDetails)throw Error(JSON.stringify(m).slice(0,1100));
      return m.result.result.value;
    }
    await send('Page.navigate',{url:pathToFileURL(path.join(original,'delivery/scene.html')).href});
    let state;
    for(let i=0;i<180;i++){await delay(400);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break;}
    if(!state?.ready)throw Error(JSON.stringify(state));
    const handoff=JSON.parse(fs.readFileSync(path.join(original,'handoff.json'),'utf8'));
    await ev('startSweep('+JSON.stringify(handoff)+')');
    // Use the actual preceding white marker. Reposition it above the apparatus.
    await ev(`window.markFrame = (() => {const film=document.createElement('canvas');film.width=1920;film.height=1080;
      const mixCtx=film.getContext('2d');${marker}
      return amount=>{mixCtx.clearRect(0,0,1920,1080);mixCtx.save();mixCtx.translate(0,-330);
        marker('?',amount);mixCtx.restore();return film.toDataURL('image/png').split(',')[1];};})()`);
    for(let i=0;i<=38;i++){
      const u=i/38, amount=u**3*(10+u*(-15+6*u));
      write('mark',i,'.png',await ev('markFrame('+amount+')'));
    }
    for(let i=0;i<=72;i++){
      // Integral of a unit-speed to zero-speed quintic smoothstep, ending at frame 639.
      const u=i/72, k=603+72*(u-2.5*u**4+3*u**5-u**6);
      write('picture',i,'.jpg',await ev('sweepFrame('+k+')'));
      if(i%24===0)console.log('Rendered',i,k);
    }
  } finally { if(ws)ws.close();proc.kill(); }
}
main().catch(e=>{console.error(e);process.exitCode=1;});
