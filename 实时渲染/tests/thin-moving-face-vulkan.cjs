// A normally moving thin disk has one transverse intersection in this aperture.
// Check all its interior pixels, including the exactly representable plane.
const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));

(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=vulkan','--disable-software-rasterizer']});
 try{
  const page=await browser.newPage({viewport:{width:192,height:120}});
  await page.goto(pathToFileURL(path.resolve(process.argv[2]||'portal_realtime_v3_3.html')).href);
  await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:180000});
  const rows=await page.evaluate(async()=>{
   const d=portalDebug,gl=d.gl,identity=[[1,0,0],[0,1,0],[0,0,1]];
   if(!/Vulkan/.test(d.getState().render.renderer))throw Error('Vulkan required');
   const keys=[[530,0],[540,0],[542,.038],[546,.038],[548,0],[555,0],[557,-.038],[561,-.038],[563,0],[575,0]]
     .map(([tau,a])=>({tau,a:[0,0,a]}));
   const mouths=[{center:[-17,0,0],basis:identity},{center:[2,0,10.5],basis:identity,motion:{reference:535,mode:'once',keys}}];
   d.setScene({params:{R:2,a:0,h:0},mouths,objects:[],settings:{fov:45,timeScale:0,dynamicScale:1,transferEnabled:false}});
   d.setPaused(true);await d.prepareRenderer();d.setSettings({debug:5});
   const width=gl.drawingBufferWidth,height=gl.drawingBufferHeight,out=[];
   const g=d.camera.geometry,tr=g.proper.tracks[1],angle=Math.tan(Math.PI/8);
   for(const T of [539,550,561,574,590])for(const side of [-1,1]){
    const q=tr.centerAt(T).z.slice(1);q[2]+=side*6;
    d.setCamera({state:{chart:0,q},mode:'static',forward:[0,0,-side],up:[0,1,0],coordinateTime:T});
    d.renderOnce();const pixels=new Uint8Array(width*height*4);gl.readPixels(0,0,width,height,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
    let missed=0,count=0,maxError=0;
    for(let y=(height>>1)-10;y<(height>>1)+10;y++)for(let x=(width>>1)-18;x<(width>>1)+18;x++){
     const i=4*(y*width+x);count++;
     if(pixels[i]!==0||pixels[i+1]!==2)missed++;
     if((x%9)||(y%7))continue;
     const k=d.camera.ray([(2*x+1-width)*angle/width,(2*y+1-height)*angle/width,1]).k;
     // In lab coordinates the entire disk is z=z_center(t). Independent of
     // the production Fermi-event solver, the intersection is monotone here.
     let lo=0,hi=16;
     for(let j=0;j<45;j++){
      const a=(lo+hi)/2,z=tr.centerAt(T+a*k[0]).z[3];
      if(side*(q[2]+a*k[3]-z)>0)lo=a;else hi=a;
     }
     const hit=g.intersectMouth4(1,q,T,k,16);
     if(!hit)throw Error('CPU missed crossing');
     maxError=Math.max(maxError,Math.abs(hit.t-(lo+hi)/2));
    }
    out.push({T,side,missed,count,maxError});
   }
   if(gl.getError()||gl.isContextLost())throw Error('WebGL context');
   return out;
  });
  console.table(rows);
  assert(rows.every(r=>r.missed===0&&r.maxError<1e-6));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

