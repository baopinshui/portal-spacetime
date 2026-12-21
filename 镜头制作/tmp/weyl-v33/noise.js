const snapshot=JSON.parse(fs.readFileSync('C:/Users/bcy00/Downloads/portal_diagnostics (6).json','utf8'));
const tag=process.argv[3]||'ref';
const stats=await ev(async ({camera,settings,render})=>{
 const d=portalDebug,g=d.gl;weyl.seek(0);d.setPaused(false);d.setSettings({...settings,timeScale:0});d.setCamera(camera);
 const raf=()=>new Promise(resolve=>requestAnimationFrame(resolve));
 await raf();await raf();
 const W=render.resolution[0],H=render.resolution[1],n=W*H;
 if(!g.getExtension('EXT_color_buffer_float'))throw Error('float');
 const f=g.createFramebuffer(),tex=g.createTexture();
 g.bindTexture(g.TEXTURE_2D,tex);g.texStorage2D(g.TEXTURE_2D,1,g.RGBA32F,W,H);
 g.bindFramebuffer(g.FRAMEBUFFER,f);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,tex,0);
 function frame(debug){
  d.setSettings({debug});d.renderOnce({size:[W,H],origin:[0,0],rect:[0,0,W,H]});const a=new Float32Array(n*4);g.readPixels(0,0,W,H,g.RGBA,g.FLOAT,a);return a;
 }
 let stats=[];
 for(let when of [camera.coordinateTime,6159.88]){
  d.setCamera({...camera,coordinateTime:when});d.setSettings({doppler:true,colorShift:true,brightnessMin:.5,brightnessMax:2});
  const img=frame(0),rays=frame(8),freq=frame(7);
  const sig={},peaks={},line=[],hist={},group={};
  let white=0,dark=0,near=0,invalid=0,hi=0,low=0;
  for(let i=0;i<img.length;i+=4){
   let [r,v,b]=[img[i],img[i+1],img[i+2]],s=rays[i+3],wind=rays[i];
   sig[s]=(sig[s]||0)+1;
   if(!Number.isFinite(r+v+b))invalid++;
   if(s!==0)continue;
   let p=-1/freq[i];if(p>64)hi++;if(p<1/64)low++;
   let wh=r>.97&&Math.max(Math.abs(r-v),Math.abs(r-b))<.000002,dk=r===0&&v===0&&b===0;
   if(Math.abs(p-64)<.0001)near++;
   if(wh){
    ++white;hist[wind]=(hist[wind]||0)+1;
    let key=p.toFixed(6);peaks[key]=(peaks[key]||0)+1;
    if(line.length<3)line.push({x:i/4%W,y:Math.floor(i/4/W),wind,p,r,v,b});
   }
   if(dk)dark++;
  }
  const dist=(next)=>{
   const c=frame(0);let k=0,max=0;
   for(let i=0;i<c.length;i+=4){
    if(rays[i+3]!==0)continue;
    const e=Math.max(Math.abs(img[i]-c[i]),Math.abs(img[i+1]-c[i+1]),Math.abs(img[i+2]-c[i+2]));
    if(e>.25)k++;
    max=Math.max(max,e);
   }
   group[next]=[k,max];
  };
  for(let scale of [63.9999,64.0001]){
   d.setCamera({...camera,coordinateTime:when,chartScale:scale});dist(scale);
  }
  stats.push({when,W,H,sig,white,dark,near,invalid,hi,low,peaks:Object.entries(peaks).sort((a,b)=>b[1]-a[1]).slice(0,8),hist,line,group});
 }
 g.bindFramebuffer(g.FRAMEBUFFER,null);g.deleteTexture(tex);g.deleteFramebuffer(f);d.setCamera(camera);d.setSettings({debug:0});
 return {stats,err:g.getError()};
},snapshot);
console.log(JSON.stringify(stats));fs.writeFileSync(path.join(here,'noise-'+tag+'.json'),JSON.stringify(stats,null,2));
await save('noise-'+tag,true);
