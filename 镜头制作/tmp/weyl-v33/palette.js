const data=await ev(()=>{
 const d=portalDebug,g=d.gl;
 weyl.seek(0);d.setPaused(true);
 g.getExtension('EXT_color_buffer_float');
 const f=g.createFramebuffer(),tex=g.createTexture();
 g.bindTexture(g.TEXTURE_2D,tex);g.texStorage2D(g.TEXTURE_2D,1,g.RGBA32F,1,1);
 g.bindFramebuffer(g.FRAMEBUFFER,f);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,tex,0);
 function one(S,options={}){
  d.setCamera({chart:0,q:[9,0,1],mode:'static',coordinateTime:0,chartScale:S,forward:[0,-1,0]});
  d.setSettings({rayMode:0,doppler:true,colorShift:true,brightnessMin:.5,brightnessMax:2,debug:0,...options});
  d.renderOnce({size:[1,1],origin:[0,0],rect:[0,0,1,1]});
  const arr=new Float32Array(4);g.readPixels(0,0,1,1,g.RGBA,g.FLOAT,arr);return Array.from(arr.slice(0,3));
 }
 const stats=[];
 for(let D of [2**-160,1/64,440/750,1,645/453,64,2**160]){
  const mid=one(D),a=one(D*(1-1e-6)),b=one(D*(1+1e-6));
  const diff=Math.max(...a.map((v,i)=>Math.abs(v-b[i])));
  if(!mid.every(Number.isFinite)||diff>.001||Math.max(...mid)===0)throw Error('unexpected display discontinuity '+D);
  stats.push({D,mid,diff});
 }
 const floor=one(1/64,{brightnessMin:0}),off=one(64,{brightnessMin:0,brightnessMax:0}),mix=one(1/64,{rayMode:1,rayMix:.5});
 g.bindFramebuffer(g.FRAMEBUFFER,null);return {stats,floor,off,mix,err:g.getError()};
});
console.log(JSON.stringify(data));fs.writeFileSync(path.join(here,'palette.json'),JSON.stringify(data,null,2))
