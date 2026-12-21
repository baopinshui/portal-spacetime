const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),{pathToFileURL}=require('node:url'),{spawnSync}=require('node:child_process');
const s=fs.readFileSync(path.join(__dirname,'chair.html'),'utf8');
let preview=s.slice(0,s.indexOf('/*optional test*/'))+s.slice(s.indexOf(' function render(){queued=false;')).replace(/\r?\n}\r?\n}catch\(e\)/,'\n}catch(e)');
const dest=path.resolve(__dirname,'../../视频输出/书桌座椅预览.html');
const i=preview.indexOf('  if(!frame||'),j=preview.indexOf(' function update()',i);
preview=preview.slice(0,i)+`  const source=draw(w,h);
  if(useImage){
    picture.src=source.toDataURL('image/jpeg',.975);
    if(canvas.firstChild!==picture)canvas.replaceChildren(picture);
  }else if(canvas.firstChild!==source)canvas.replaceChildren(source);
 }
 const picture=new Image(),toggle=document.getElementById('compat');
 picture.alt='书桌座椅';picture.draggable=false;canvas=document.createElement('main');
 let useImage=false;
 toggle.onclick=()=>{useImage=!useImage;toggle.setAttribute('aria-pressed',String(useImage));toggle.classList.toggle('active',useImage);update()};
`+preview.slice(j);
preview=preview.replace('canvas{display:block;', 'main,main canvas,main img{display:block;').replace('canvas:active','main:active').replace('<span>拖动','<button type="button" id="compat" aria-pressed="false" title="若画面空白，请切换显示方式">兼容显示</button><span>拖动').replaceAll("querySelectorAll('button')","querySelectorAll('button[data-key]')").replace('max-width:640px','max-width:740px').replace('padding:10px 7px','padding:10px 5px');
const check=process.argv.includes('compat'),target=check?path.resolve(__dirname,'test-compat.html'):dest;
if(check)preview=preview.replace('window.onresize=update;', 'window.onresize=update;document.querySelector("[data-key=side]").click();toggle.click();render();');
fs.writeFileSync(target,preview);
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'desk-chair-check-'));
const snap=path.join(__dirname,check?'compat.png':'interactive.png');
const run=spawnSync('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new',...(process.argv.includes('vk')?['--use-angle=vulkan']:[]),'--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--disable-background-networking','--window-size=1100,820',...(process.argv.includes('local')?['--no-sandbox']:[]),'--screenshot='+snap,'--virtual-time-budget=1500',pathToFileURL(target).href],{windowsHide:true,encoding:'utf8',timeout:45000});
console.log(dest,run.status,run.stderr.slice(-300));



