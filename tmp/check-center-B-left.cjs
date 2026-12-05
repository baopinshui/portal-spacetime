const fs=require('node:fs'),path=require('node:path');
(async()=>{
const port=fs.readFileSync('tmp/center-B-left-view/DevToolsActivePort','utf8').split(/\r?\n/)[0];
const page=(await (await fetch('http://127.0.0.1:'+port+'/json/list')).json()).find(x=>x.url.includes('portal_realtime'));
if(!page) throw Error('Missing portal page');
const sock=new WebSocket(page.webSocketDebuggerUrl);await new Promise(ok=>sock.onopen=ok);
let i=0;const callbacks=new Map();sock.onmessage=e=>{const p=JSON.parse(e.data);if(p.id){callbacks.get(p.id)?.(p);callbacks.delete(p.id)}};
const send=(method,params={})=>new Promise((ok,no)=>{const id=++i;callbacks.set(id,p=>p.error?no(Error(JSON.stringify(p.error))):ok(p.result));sock.send(JSON.stringify({id,method,params}))});
const ev=async expression=>(await send('Runtime.evaluate',{expression,returnByValue:true})).result.value;
console.log('initial',await ev('JSON.stringify(window.portalDebug?.getState()?.render)'));
const root=(await send('DOM.getDocument')).root.nodeId;
const node=(await send('DOM.querySelector',{nodeId:root,selector:'#sceneFolderFiles'})).nodeId;
await send('DOM.setFileInputFiles',{nodeId:node,files:[path.resolve('examples/正中翻转_B左A右')]});
for(let n=0;n<180;n++){
 await new Promise(ok=>setTimeout(ok,2000));let info=await ev('(()=>{let d=portalDebug.getState();return [d.elasticResult?.asset,document.querySelector("#elasticStatus")?.textContent,d.render?.stage,d.render?.frameCount,d.render?.stopped,document.querySelector("#sceneIOStatus")?.textContent]})()'); if(n%10===0) console.log(info);
 if(info?.[0]==='rel_center_B_left.psolid.gz'&&info[3]>2&&!info[4]&&!info[1].includes('正在')){console.log('loaded',info);break}
 if(n===179)console.log('Timed out',info);
}
fs.writeFileSync('tmp/center-b-left-check.png',Buffer.from((await send('Page.captureScreenshot')).data,'base64'));sock.close();
})().catch(e=>{console.error(e);process.exitCode=1});
