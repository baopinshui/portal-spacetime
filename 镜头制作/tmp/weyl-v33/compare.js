const stats=await ev(()=>{
 const d=portalDebug,g=d.gl;d.geometry.stepAngle=.008;
 d.setPaused(true);
 const f=g.createFramebuffer(),tex=g.createTexture();
 if(!g.getExtension("EXT_color_buffer_float"))throw Error("float");
 const h=270,w=480;
 g.bindTexture(g.TEXTURE_2D,tex);g.texStorage2D(g.TEXTURE_2D,1,g.RGBA32F,w,h);
 g.bindFramebuffer(g.FRAMEBUFFER,f);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,tex,0);
 function frame(debug){
  d.setSettings({debug});d.renderOnce({size:[w,h],origin:[0,0],rect:[0,0,w,h]});const a=new Float32Array(w*h*4);g.readPixels(0,0,w,h,g.RGBA,g.FLOAT,a);
  return a;
 }
 const result=[];
 for(const [time,view] of [[-16,0],[0,0],[16,0],[16,2],[0,4],[16,1]]){
 weyl.seek(time);weyl.view(view);
 const a=frame(8),b=frame(7),c=frame(6),st=d.getState(),{camera:cam}=st;
 const data={time,view,f:g.checkFramebufferStatus(g.FRAMEBUFFER),status:{},compared:0,events:0,err:0,wind:0,errors:[],line:[]};
 for(let j=0;j<h;j++)for(let i=0;i<w;i++){
  const idx=(j*w+i)*4,wind=a[idx],events=a[idx+1],err=a[idx+2],status=a[idx+3];
  data.err=Math.max(data.err,err);data.wind=Math.max(data.wind,Math.abs(wind));
  if(i%10===0&&i>100&&i<340&&j===135)data.line.push([i,wind,events,status]);
  data.status[status]=(data.status[status]||0)+1;
  if(status||events===0||idx%44)continue;
  const s=Math.tan(st.settings.fov*Math.PI/360)/w;
  let n=[(2*i+1-w)*s,(2*j+1-h)*s,1],k=[-1,...[1,2,3].map(z=>cam.E.reduce((x,v,l)=>x+v[z]*n[l]/Math.hypot(...n),0))];
  const tr=weyl.trace(cam.state,cam.coordinateTime,k,1e28,[],1,events);
  if(!tr.ok||tr.state.chart!==0){data.bad=(data.bad||0)+1;continue;}
  const delta=Math.hypot(...tr.k.map((v,l)=>v-b[idx+l]*tr.S));
  const dot=(u,v)=>u.reduce((a,x,i)=>a+x*v[i],0),diff=[...c.slice(idx,idx+4)].map((v,i)=>v-[tr.time,...tr.state.q][i]),dp=dot(diff,tr.k)/dot(tr.k,tr.k),pos=Math.hypot(...diff.map((v,i)=>v-dp*tr.k[i]))/(1+Math.hypot(...diff));
  if(delta>.005||pos>.005){data.events++;if(data.errors.length<2)data.errors.push({i,j,k,pos,tr:tr.k,s:tr.S,n:tr.transitions,x:Array.from(c.slice(idx,idx+4)),b:Array.from(b.slice(idx,idx+4)),delta,wind,events});}
  data.compared++;
 }
 result.push(data);
 }
 g.bindFramebuffer(g.FRAMEBUFFER,null);return result;
});
console.log(stats.map(({time,view,compared,bad,events})=>({time,view,compared,bad,events})));fs.writeFileSync(path.join(here,'compare.json'),JSON.stringify(stats,null,2));
