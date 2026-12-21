const fs=require('fs'), path=require('path'),os=require('os'),{spawnSync}=require('child_process'),{pathToFileURL}=require('url');
const src=fs.readFileSync(path.resolve(__dirname,'../../剪辑/场景模板/绿板桌面/desk.html'),'utf8');
const scripts=['studio/core','embedding/paper-film','embedding/desk','embedding/paper-render'].map(k=>{
 const start=src.indexOf('<script data-source="'+k+'.js">'); if(start<0)throw Error(k);return src.slice(start,src.indexOf('</script>',start)+9);
}).join('\n')
.replace('  slab(0,17.5,-8.8','  const floorEnd=data.length/12;\n  slab(0,17.5,-8.8')
.replace('  chair();','  chair();\n  const chairEnd=data.length/12;')
.replace('count:data.length/12,deskCount,casters:', 'count:data.length/12,deskCount,floorEnd,chairEnd,casters:')
.replace('const shadowKey=[isolated,','const shadowKey=[window.alone,isolated,')
.replace('gl.drawArrays(gl.TRIANGLES,0,desk.deskCount);gl.drawArrays(gl.TRIANGLES,...desk.casters);','if(window.alone){gl.drawArrays(gl.TRIANGLES,desk.casters[0],desk.chairEnd-desk.casters[0]);}else{gl.drawArrays(gl.TRIANGLES,0,desk.deskCount);gl.drawArrays(gl.TRIANGLES,...desk.casters);}')
.replace('gl.drawArrays(gl.TRIANGLES,0,desk.count);','if(window.alone){gl.drawArrays(gl.TRIANGLES,desk.deskCount,desk.floorEnd-desk.deskCount);gl.drawArrays(gl.TRIANGLES,desk.casters[0],desk.chairEnd-desk.casters[0]);}else gl.drawArrays(gl.TRIANGLES,0,desk.count);');
const file=path.join(__dirname,'chair.html');
let page=fs.readFileSync(path.join(__dirname,'viewer.html'),'utf8').replace('<!--source-->',()=>scripts);
fs.writeFileSync(file,page);
const testFile=path.join(__dirname,'verify.html');
if(process.argv[3]==='rays'){
 const read=f=>fs.readFileSync(path.resolve(__dirname,f),'utf8');
 const base='../../剪辑/场景模板/绿板桌面/',frag=read(base+'release-desk.frag');
 const gpu=frag.slice(frag.indexOf('uniform highp sampler2D nodes'),frag.indexOf('in vec2 radialParam,meridianParam;in vec2 diskParam;uniform int entryPatch;'));
 const test=read(base+'bvh.js')+'\n'+read('raytest.js').replace('/*optics*/',()=>gpu);
 fs.writeFileSync(testFile,page.replace('/*optional test*/',()=>test));
}
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'desk-chair-'));
const run=spawnSync('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--use-angle=vulkan','--user-data-dir='+profile,'--no-first-run','--no-default-browser-check','--disable-background-networking','--dump-dom',pathToFileURL(process.argv[3]==='rays'?testFile:file).href+'?export='+process.argv[2]],{windowsHide:true,encoding:'utf8',maxBuffer:64*1024*1024,timeout:45000});
const shots=[...run.stdout.matchAll(/<output id="([a-z]+)">data:image\/png;base64,([^<]+)<\/output>/g)];
for(const [,name,data] of shots){fs.writeFileSync(path.join(__dirname,name+'.png'),Buffer.from(data,'base64')); console.log(name,data.length);}
if(!shots.length||(process.argv[3]==='rays'&&!shots.some(r=>r[1]==='rays'))){console.error(run.error,run.status,run.stderr.slice(-1200),run.stdout.slice(-600));process.exitCode=1}


