const {chromium}=require(require('path').join(require('os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright'));
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),{spawn}=require('node:child_process'),{pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
(async()=>{const folder=fs.mkdtempSync(path.join(os.tmpdir(),'portal-editor-qa-')),file=path.resolve('剪辑/分镜/时间机器预演/过顶翻转_相机轨迹编辑器.html'),url=pathToFileURL(file).href;
const proc=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--no-sandbox','--use-angle=vulkan','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+folder,'--window-size=1360,820',url],{stdio:'ignore'});
let b;try{const portPath=path.join(folder,'DevToolsActivePort');for(let i=0;i<100&&!fs.existsSync(portPath);i++)await new Promise(r=>setTimeout(r,80));
const port=fs.readFileSync(portPath,'utf8').split(/\r?\n/)[0];b=await chromium.connectOverCDP('http://127.0.0.1:'+port);const p=b.contexts()[0].pages().find(p=>p.url().startsWith('file:'));await p.waitForFunction(()=>typeof railMap!=='undefined'&&railMap?.right>100);
const results=await p.evaluate(()=>{
const m=defaults();const s=.25;const old=pose(m,s);m.position[2].offset=[.08,.02,-.04];const next=pose(m,s);
const diff=(a,b)=>Math.max(...a.flat().map((x,i)=>Math.abs(x-b.flat()[i])));
const independent=diff(old.axes,next.axes);m.aimSpace='followCube';const follow=pose(m,s);
m.aimSpace='independent';m.orientation[2].time+=.04;const mod=pose(m,s);
const end=m.orientation.at(-1);end.time=T-.075;
const hold=diff(pose(m,T-.06).axes,pose(m,T-.01).axes);
return {independent,followResponse:diff(follow.axes,next.axes),orientationTiming:diff(mod.axes,next.axes),hold,sourceDuration:T,visible:!document.hidden};});
console.log(results);assert.ok(results.visible&&results.independent===0&&results.followResponse>.0001&&results.orientationTiming>.001&&results.hold===0);
}finally{if(b){const c=await b.newBrowserCDPSession();await c.send('Browser.close').catch(()=>{})}else proc.kill()}})().catch(e=>{console.error(e);process.exitCode=1})
