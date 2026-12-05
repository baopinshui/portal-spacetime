const fs=require('fs'),path=require('path'),os=require('os'),{spawn}=require('child_process'),{pathToFileURL}=require('url'),{once}=require('events');
(async()=>{
const mode=process.argv[2],dir=__dirname,out=path.join(dir,'cache',mode);fs.mkdirSync(out,{recursive:true});
const prof=fs.mkdtempSync(path.join(dir,'cache','chrome-')),file="D:\\传送门\\portal_realtime_v3_3.html";
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--allow-file-access-from-files','--disable-accelerated-2d-canvas','--headless=new','--no-sandbox','--use-angle=vulkan','--enable-unsafe-webgpu','--remote-debugging-port=0','--user-data-dir='+prof,'about:blank'],{windowsHide:true,stdio:'ignore'});let enc;
try{
const delay=ms=>new Promise(r=>setTimeout(r,ms));let port;for(let i=0;i<100&&!port;i++){await delay(150);try{port=fs.readFileSync(path.join(prof,'DevToolsActivePort'),'utf8').split(/\r?\n/)[0]}catch{}}
const pages=await(await fetch('http://localhost:'+port+'/json/list')).json(),ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await once(ws,'open');let id=0,pending=new Map();ws.onmessage=e=>{let m=JSON.parse(e.data);if(pending.has(m.id)){pending.get(m.id)(m);pending.delete(m.id)}};function send(method,params){return new Promise(r=>{pending.set(++id,r);ws.send(JSON.stringify({id,method,params}))})}async function ev(expression){let m=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(m.result?.exceptionDetails||m.error)throw Error(JSON.stringify(m).slice(0,3500));return m.result.result.value}
await send('Page.navigate',{url:pathToFileURL(file).href});
let state;
for(let j=0;j<900;j++){await delay(250);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break;}
if(!state?.ready)throw Error('Native renderer '+JSON.stringify(state));
const config=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const accepted=await ev('portalDebug.loadDocument('+JSON.stringify(config)+').then(()=>{portalDebug.setPaused(true);return portalDebug.prepareRenderer()}).then(()=>true)');
if(!accepted)throw Error('Scene import failed');
const measured=await ev(`(()=>{
  portalDebug.setPaused(true);
  const p=portalDebug,g=p.geometry,C=ProperPortal,s=p.getState(),cam=s.camera;
  const unit=v=>C.mul(v,1/C.norm(v)),savedEnter=g._enter4,savedExit=g._exit4,trace=[];
  g._enter4=function(hit,k,vs){trace.push({in:hit.i,face:hit.face,T:hit.localTime});return savedEnter.call(this,hit,k,vs);};
  g._exit4=function(st,t,k,vs,side){
    const res=savedExit.call(this,st,t,k,vs,side);
    trace.push({out:2*(st.pair||0)+(side>0?1:0),chart:st.chart,T:t,position:res.state.q,k:res.k});
    return res;
  };
  const ball=s.objects.find(o=>o.id==='sphere2'),test=[];
  try{
    for(const [x,y] of [[1213,451],[1170,520],[1190,400],[421,513]]){
      trace.length=0;
      const f=Math.tan(s.settings.fov*Math.PI/360),n=unit([(2*(x+.5)-1920)/1920*f,(1080-2*(y+.5))/1920*f,1]);
      const dir=[0,1,2].map(j=>n.reduce((sum,a,i)=>sum+a*cam.E[i][1+j],0));
      const result=g.advance4(cam.state,cam.coordinateTime,[-1,...dir],14);
      if(!result.ok)throw Error(result.reason);
      const exit=trace.find(v=>v.out!==undefined);
      const origin=exit?exit.position:cam.state.q, outgoing=exit?unit(exit.k.slice(1)):dir;
      const to=C.sub(ball.position,origin),along=C.dot(to,outgoing);
      const miss=C.norm(C.sub(to,C.mul(outgoing,along)));
      if(miss>=ball.size[0]||along<=0)throw Error('Ray missed the ball '+[x,y,miss]);
      if(x>960&&(trace.length!==2||trace[0].in!==0||exit?.out!==0||exit.chart===3))throw Error('Unexpected reflection '+JSON.stringify(trace));
      if(x<960&&trace.length)throw Error('Obscured direct ray');
      test.push({pixel:[x,y],events:trace.slice(),ballImpactParameter:miss});
    }
  }finally{g._enter4=savedEnter;g._exit4=savedExit;}
  return {camera:cam,params:s.params,settings:s.settings,test};
})()`);
fs.writeFileSync(path.join(out,'verified.json'),JSON.stringify(measured,null,2));
console.log(JSON.stringify({pose:measured.camera.state.q,finalT:measured.camera.coordinateTime,tests:measured.test.map(t=>[t.pixel,t.events.map(e=>e.in??e.out),t.ballImpactParameter])}));

ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});







