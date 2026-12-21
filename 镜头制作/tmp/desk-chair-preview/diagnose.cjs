const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),{pathToFileURL}=require('node:url'),{spawnSync}=require('node:child_process');
const s=fs.readFileSync(path.join(__dirname,'chair.html'),'utf8');
const preview=s.slice(0,s.indexOf('/*optional test*/'))+s.slice(s.indexOf(' function render(){queued=false;')).replace(/\r?\n}\r?\n}catch\(e\)/,'\n}catch(e)');
const dest=path.resolve(__dirname,'../../视频输出/书桌座椅预览.html');
const diag=path.resolve(__dirname,'diagnose.html');
const report=`const gl=draw(frame.width,frame.height).getContext('webgl2');
const diagEl=document.createElement('pre');
diagEl.textContent=JSON.stringify({render:gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL),gc:gl.getError(),lost:gl.isContextLost(),pixels:frame.data.slice(0,8),canvas2d:canvas.toDataURL().length,webgl:gl.canvas.toDataURL().length});
diagEl.style='position:fixed;left:0;top:10px;background:navy;z-index:8;font:14px monospace;white-space:pre-wrap';document.body.append(diagEl);`;
fs.writeFileSync(diag,preview.replace("document.body.prepend(canvas);",()=>"document.body.prepend(canvas);"+report));
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'desk-chair-check-'));
const snap=path.join(__dirname,'diagnose.png');
const run=spawnSync('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new',...(process.argv.includes('vk')?['--use-angle=vulkan']:[]),'--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--disable-background-networking','--window-size=1100,820','--screenshot='+snap,'--dump-dom',...(process.argv.includes('virtual')?['--virtual-time-budget=1500']:[]),...(process.argv.includes('local')?['--no-sandbox']:[]),pathToFileURL(diag).href],{windowsHide:true,encoding:'utf8',timeout:45000});
console.log(dest,run.status,run.stderr.slice(-900),run.stdout.match(/<pre[^>]*>.*?<\/pre>/)?.[0]);



