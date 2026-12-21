const test=await ev(()=>{
 const d=portalDebug,g=d.gl;d.setPaused(true);d.geometry.stepAngle=.015;
 const f=g.createFramebuffer(),tex=g.createTexture();
 g.getExtension("EXT_color_buffer_float");
 const h=270,w=480;
 g.bindTexture(g.TEXTURE_2D,tex);g.texStorage2D(g.TEXTURE_2D,1,g.RGBA32F,w,h);
 g.bindFramebuffer(g.FRAMEBUFFER,f);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,tex,0);
 function pix(debug,i,j,budget){
  d.setSettings({debug,budget});d.renderOnce({size:[w,h],origin:[0,0],rect:[i,j,1,1]});
  const a=new Float32Array(4);g.readPixels(i,j,1,1,g.RGBA,g.FLOAT,a);return Array.from(a);
 }
 let rows=[];
 for(let [i,j,time] of [[245,75,0],[219,52,16],[302,81,-16]]){
  weyl.seek(time);weyl.view(0);
  const st=d.getState(),cam=st.camera,s=Math.tan(st.settings.fov*Math.PI/360)/w;
  let n=[(2*i+1-w)*s,(2*j+1-h)*s,1],k=[-1,...[1,2,3].map(z=>cam.E.reduce((x,v,l)=>x+v[z]*n[l]/Math.hypot(...n),0))];
  let last=0,round=num=>Number(num.toFixed(7));
  for(let budget=1;budget<300;budget++){
   let [wind,events,err,status]=pix(8,i,j,budget);
   if(events!==last||status===0){
    let tr=weyl.trace(cam.state,cam.coordinateTime,k,1e12,[],1,events);
    let cpu=[tr.time,...tr.state.q],gpu=pix(6,i,j,budget),cpuK=tr.k.map(v=>v/tr.S),gpuK=pix(7,i,j,budget);
    rows.push({i,budget,wind,events,status,cpu:cpu.map(round),gpu:gpu.map(round),cpuK:cpuK.map(round),gpuK:gpuK.map(round),err});
    last=events;if(!status)break;
   }
  }
 }
 return rows;
});fs.writeFileSync(path.join(here,'angles.json'),JSON.stringify(test,null,1));console.log(test.filter(r=>r.i===245).map(r=>[r.budget,r.wind,r.events,r.status,r.cpu.join(' '),r.gpu.join(' '),r.cpuK.join(' '),r.gpuK.join(' ')].join(' | ')).join('\n'));
