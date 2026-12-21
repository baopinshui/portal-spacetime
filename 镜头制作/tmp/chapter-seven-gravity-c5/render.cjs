const fs = require('fs');
const path = require('path');
const {spawn} = require('child_process');
const {once} = require('events');
const {pathToFileURL} = require('url');
const {setTimeout: delay} = require('timers/promises');

async function render() {
  const dir = __dirname;
  const scout = process.argv.includes('--scout');
  const width = scout ? 960 : 1920;
  const out = path.join(dir,scout ? 'scout-camera' : 'frames-frequency');
  fs.mkdirSync(out,{recursive:true});
  const states = JSON.parse(fs.readFileSync(path.join(dir,'states.json'),'utf8'));
  let html = fs.readFileSync('portal_realtime_v3_3.html','utf8');
  html=html.replaceAll('void shadeObjectHit(', 'vec4 shotSupportU;\nvoid shadeObjectHit(');
  html=html.replace(/sourceEnergy=emitterFrequency\(K,(nearestAttached\?nearestAttachedU:obj\(row,1\)|obj\(row,1\)),rayScale\);/g,(_,u)=>'sourceEnergy=emitterFrequency(K,meta.y==17.?shotSupportU:('+u+'),rayScale);');
  const supports=fs.readFileSync(path.join(dir,'surfaces.glsl'),'utf8');
  html=html.replaceAll('float scene4(',supports+'\nfloat scene4(');
  html=html.replaceAll('vec4 offset=X-O;', 'if(meta.y==17. && (int(info.w+.5)==4 || int(info.w+.5)==2)){shotSupport(row,int(info.w+.5),O.yzw,sz.xyz,X,K,best);continue;}\n    vec4 offset=X-O;');
  const init = 'syncParameters();syncCameraUI();initialize();';
  if (html.split(init).length!==2) throw Error('native init hook');
  const file = path.join(dir,'scene.html');
  fs.writeFileSync(file,html.replace(init,()=>fs.readFileSync(path.join(dir,'scene.js'),'utf8')+'\n'+init));
  const profile = fs.mkdtempSync(path.join(dir,'chrome-'));
  const chrome = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',[
    '--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu',
    '--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'
  ],{windowsHide:true,stdio:'ignore'});
  let ws;
  try{
    let port;
    for(let k=0;k<160&&!port;k++){
      await delay(150);
      try {port=fs.readFileSync(path.join(profile,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0];}catch{}
    }
    if(!port)throw Error('Chrome startup timeout');
    const pages=await(await fetch('http://localhost:'+port+'/json/list')).json();
    ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);
    await once(ws,'open');
    let id=0;
    const pending = new Map();
    ws.onmessage = e=>{
      const m=JSON.parse(e.data);
      if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id);}
    };
    const send=(method,params)=>new Promise(resolve=>{
      pending.set(++id,resolve);ws.send(JSON.stringify({id,method,params}));
    });
    async function ev(expression){
      const m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
      if(m.error||m.result?.exceptionDetails)throw Error(JSON.stringify(m.result?.exceptionDetails??m.error).slice(0,2400));
      return m.result.result.value;
    }
    await send('Page.navigate',{url:pathToFileURL(file).href});
    let status;
    for(let k=0;k<240;k++){
      await delay(500);status=await ev('window.portalDebug?.getState().render');
      if(status?.ready||status?.stopped)break;
    }
    if(!status?.ready)throw Error(JSON.stringify(status));
    console.log('Vulkan',status.renderer,width);
    await ev('makeComparisonFrames('+width+')');
    const frames = scout ? [0,82,150,191,235,300,374,442,522,555,620] : Array.from({length:621},(_,i)=>i);
    for(const side of ['L','R']){
      for(const k of frames){
        if((side==='R'&&k<=114)||(side==='L'&&k>=555))continue;
        const dest=path.join(out,side+String(k).padStart(4,'0')+'.jpg');
        if(fs.existsSync(dest))continue;
        const blob=await ev('comparisonFrame('+JSON.stringify(states[side][k])+')');
        fs.writeFileSync(dest+'.part',Buffer.from(blob,'base64'));
        fs.renameSync(dest+'.part',dest);
      if(k%60===0)console.log(side,k,Date.now());
      }
    }
    console.log('Primary motion audit',await ev('window.rindlerAudit'));
    const end=JSON.parse(fs.readFileSync(path.join(dir,'rest.scene.json'),'utf8'));
    if(!await ev('portalDebug.loadDocument('+JSON.stringify(end)+')'))throw Error('end state failed native reload');
    if(!await ev('portalDebug.getState().settings.colorShift && portalDebug.getState().settings.doppler'))throw Error('frequency setting did not persist');
    console.log('Resting scene native reload OK with both frequency controls on');
  } finally {ws?.close();chrome.kill();}
}
render().catch(e=>{console.error(e);process.exitCode=1;});
