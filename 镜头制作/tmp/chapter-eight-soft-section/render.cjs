const fs=require('fs'),path=require('path'),start=require('../chapter-eight-clock-test/start.cjs');
const read=f=>fs.readFileSync(f,'utf8'),json=f=>JSON.parse(read(f).replace(/^\uFEFF/,''));
const folder=read('scratch.txt'),{R,a,D,topo,frames}=json('rig.json');
const sets={scout:[1,44,82,120,149,184,205,231,246,265,291,304,319,344,366,389,411,440,475,512,552,580,606,620]};
const name=process.argv[2]||'scout',full=name=='final',w=full?1920:960,h=w*9/16,ss=2;
const target=path.join(folder,name);fs.mkdirSync(target,{recursive:true});
const list=process.argv.length>3?process.argv.slice(3).map(Number):(full?Array.from({length:621},(_,i)=>i):sets.scout);
const field=fs.readFileSync(path.join(folder,'saved.bin')),track=new Float32Array(field.buffer,field.byteOffset,field.length/4);
const count=topo.nv*4;
if(track.length!==count*301)throw Error('archive');
function sample(t){
   const lo=Math.min(Math.floor(t),299),a=lo*count,b=a+count,f=t-lo;
   if(f<0||f>1)throw Error('no extrapolation');
   const raw=Buffer.allocUnsafe(count*4),arr=new Float32Array(raw.buffer,raw.byteOffset,count);
   for(let i=0;i<count;i++)arr[i]=track[a+i]+(track[b+i]-track[a+i])*f;
   return raw.toString('base64');
}
start(w*ss,h*ss,async page=>{
 const cfg=json('../chapter-eight-soft-turn/v33-724.json');
 const msg=await page.evaluate(async cfg=>{const d=portalDebug;d.setScene(cfg);d.setPaused(true);await d.prepareRenderer();d.setPaused(true);return d.getState().render.renderer},cfg);
 console.log(msg);
 console.log(await page.evaluate(eval(read('stage.js')),{w,h,ss,cfg,topo,R,a,D,vs:read('shader.vert'),fs:read('shader.frag'),verts:fs.readFileSync('verts.bin').toString('base64'),indices:fs.readFileSync('indices.bin').toString('base64')}));
 let t=Date.now();
 for(const k of list){
    const o=frames[k],dst=path.join(target,k+'.png');
    if(fs.existsSync(dst))continue;
    const src=await page.evaluate(m=>window.shot(m),{o,A:sample(o.clockA),B:sample(o.clockB)});
    fs.writeFileSync(dst+'.work',Buffer.from(src,'base64'));fs.renameSync(dst+'.work',dst);
    if(!full||k%30===0)console.log(k,(Date.now()-t)*.001);
 }
 console.log('Done',(Date.now()-t)*.001);
}).catch(e=>{console.error(e.stack);process.exitCode=1});
