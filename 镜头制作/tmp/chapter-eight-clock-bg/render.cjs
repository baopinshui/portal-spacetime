const fs=require('fs'),path=require('path'),os=require('os'),start=require('../chapter-eight-clock-test/start.cjs');
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'portal08-fade-'));fs.writeFileSync('scratch.txt',dir);
const read=name=>JSON.parse(fs.readFileSync(name,'utf8').replace(/^\uFEFF/,''));
const sleep=t=>new Promise(r=>setTimeout(r,t));
const report=s=>{console.log(s);fs.appendFileSync('render.log',new Date().toISOString()+' '+s+'\n')};
start(960,540,async page=>{
 const cfg=read('../chapter-eight-soft-turn/v33-724.json');
 cfg.camera.coordinateTime=0;
 const a=await page.evaluate(async cfg=>{
  const d=portalDebug;d.setScene(cfg);d.setPaused(true);await d.prepareRenderer();d.setPaused(true);
  return {stock:d.getStock(),stats:d.getState().settings,renderer:d.getState().render.renderer}
 },cfg);
 fs.writeFileSync('stock.json',JSON.stringify(a,null,2));report('ready '+a.renderer);
 let active=Date.now();
 while(Date.now()-active<1200000){
   if(!fs.existsSync('job.json')){await sleep(350);continue;}
   const job=read('job.json');fs.renameSync('job.json',job.id+'.job');if(job.stop)return;
   try{
     const folder=path.join(dir,job.id);fs.mkdirSync(folder,{recursive:true});
     const data=read('../chapter-eight-clock-test/take.json'), w=job.w,h=w*9/16,ss=job.ss||1;
     await page.setViewportSize({width:w*ss,height:h*ss});
     const stats=await page.evaluate(eval(fs.readFileSync('../chapter-eight-clock-test/pull.js','utf8')), {w,h,ss,base:job.empty ? cfg.objects : data.base.concat(read('scenery.json')),cube:data.cube});
     report(job.id+' '+JSON.stringify(stats).slice(0,480));
     const t=Date.now();let count=0;
     for(let k of job.frames){
       const file=path.join(folder,String(k).padStart(4,'0')+'.png');
       if(fs.existsSync(file))continue;
       const r=await page.evaluate(o=>window.stage(o),data.frames[k]);
       if(r.info)report(k+' '+JSON.stringify(r.info).slice(0,360));
       fs.writeFileSync(file+'.partial',Buffer.from(r.png,'base64'));fs.renameSync(file+'.partial',file);
       if(!count||(++count)%60===0)report(job.id+' '+k+' '+(Date.now()-t)+' ms');
       if(!count)count++;
       if(fs.existsSync('pause.txt')){fs.renameSync('pause.txt',job.id+'.stopped');break;}
     }
     report(job.id+' end '+(Date.now()-t)+' ms');
   }catch(e){report(job.id+' error '+String(e.stack).slice(0,1300));}
   active=Date.now();
 }
}).catch(e=>{report(String(e.stack).slice(0,1700));process.exitCode=1});

