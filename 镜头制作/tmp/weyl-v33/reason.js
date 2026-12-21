const test = await ev(()=>{
 const d=portalDebug,g=d.gl; weyl.seek(-16);d.setPaused(true);
 g.getExtension('EXT_color_buffer_float');const f=g.createFramebuffer(),tex=g.createTexture();
 const h=237,w=478;
 g.bindTexture(g.TEXTURE_2D,tex);g.texStorage2D(g.TEXTURE_2D,1,g.RGBA32F,w,h);
 g.bindFramebuffer(g.FRAMEBUFFER,f);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,tex,0);
 function image(debug,opt={}){
  d.setSettings({debug,...opt});d.renderOnce({size:[w,h],origin:[0,0],rect:[0,0,w,h]});const a=new Float32Array(w*h*4);g.readPixels(0,0,w,h,g.RGBA,g.FLOAT,a);return a;
 }
 function pose(n,fwd,q=[.65,-.33,1.33],t=.17){
  let eta=n*Math.atanh(.1),U=[Math.cosh(eta),0,0,Math.sinh(eta)];
  d.setCamera({chart:0,q,coordinateTime:t,chartScale:2**(-Math.abs(n)),referenceSeconds:-16,mode:'static',forward:fwd,U});
  const c=d.camera;const o=c.E.map(([t,x,y,z])=>[Math.sinh(eta)*z,x,y,Math.cosh(eta)*z]);
  d.setCamera({chart:0,q,coordinateTime:t,chartScale:2**(-Math.abs(n)),referenceSeconds:-16,mode:'static',forward:fwd,U,E:o});
  d.setSettings({fov:79});
 }

const cases=[];
for(let [j,q,t,ref] of [[5,[.65,-.33,1.33],.17,-16],[3,[.81,.95,1.49],5.72,44.19]]){
 const eta=j*Math.atanh(.1),U=[Math.cosh(eta),0,0,Math.sinh(eta)];
 const boost=([x,y,z])=>[U[3]*z,x,y,U[0]*z];
 function setup(a){let theta=a*Math.PI/180,si=Math.sin(theta),co=Math.cos(theta);
  const E=[[-1,0,0],[0,co,si],[0,-si,co]].map(boost);
  d.setCamera({chart:0,q,coordinateTime:t,chartScale:2**(-j),referenceSeconds:ref,mode:'static',U,E});
  d.setSettings({fov:79});return E[2];
 }
 const px=(mode,dbg,red=false,bright=false)=>{
  d.setSettings({debug:dbg,rayMode:mode,doppler:bright,colorShift:red,brightnessMin:.5,brightnessMax:2});
  d.renderOnce({size:[1,1],origin:[0,0],rect:[0,0,1,1]});const a=new Float32Array(4);g.readPixels(0,0,1,1,g.RGBA,g.FLOAT,a);return Array.from(a);
 };
 for(let angle of [30,20,45,60,70,75,80,90,100,115,135,165]){
  const N=setup(angle),k=N.map((x,i)=>x-U[i]);
  const sp=px(1,8),nu=px(0,8),x=px(0,6),K=px(0,7),D=-1/K[0],base=px(0,0),bright=px(0,0,false,true),red=px(0,0,true),both=px(0,0,true,true);
  const r=weyl.trace({chart:0,q},t,k,1e12,[],2**(-j),nu[1]);
  const path=[];
  if(angle===30)for(let h=0;h<=nu[1];h++){
   let step=weyl.trace({chart:0,q},t,k,1e12,[],2**(-j),h);
   path.push([step.state.chart,Math.log2(step.S),step.time,...step.state.q,step.k[3]]);
  }
  cases.push({j,angle,sp,nu,x,K,D,base,bright,red,both,k,N,check:r.S/-r.k[0],path});
 }
}
g.bindFramebuffer(g.FRAMEBUFFER,null);return cases;});fs.writeFileSync(path.join(here,'reason.json'),JSON.stringify(test,null,2));
for(let c of test)console.log(c.j,c.angle,'space',c.sp[3],'light',c.nu[3],c.nu[0],c.nu[1],c.x[2].toFixed(3),c.D.toPrecision(4),c.check.toPrecision(4),...['base','bright','red','both'].map(k=>c[k].slice(0,3).map(x=>Math.round(x*255)).join(',')))
