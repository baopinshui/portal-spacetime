const test=await p.evaluate(c=>{
const d=portalDebug,gl=d.gl;
const ext=gl.getExtension('EXT_color_buffer_float'),tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,1920,1080);
const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);
const sample=i=>{const a=new Float32Array(4);d.setSettings({debug:i});d.renderOnce({size:[1921,1081],rect:[960,540,1,1],origin:[0,0]});gl.readPixels(960,540,1,1,gl.RGBA,gl.FLOAT,a);return [...a]};
const g=d.geometry,rows=[];let skips=0;
for(const t of [-10,-8,-6,-5,-3.5,-3,-1,0,1,4,7,10])for(let a=-55;a<55.01;a+=5){
 const start=cameraAt(t,c),y=(position(t).yaw+a)*Math.PI/180;
 start.forward=[-Math.cos(y),0,Math.sin(y)];
 d.setCamera(start);
 let last;
 g.capture=(st,T,k,logE,q)=>{if(!q)last={k:[...k],x:[T-(c===1.5?c*t:0),...st.q],logE}};
 const r=g.advance4(start.state,c*t,[-1,...start.forward],1e6);
 const F=last.k;
 if(!r.ok||r.state.chart){skips++;continue}
 const [power,status]=sample(10);
 if(status!==0)throw Error('status '+status+' '+t+' '+a);
 if(Math.abs(last.logE)>80){
  rows.push({t,a,dx:0,dk:Math.abs(power-last.logE)/Math.abs(last.logE),F,logE:last.logE,power});continue;
 }
 const X=sample(6),K=sample(7).map(v=>v/2**last.logE),E=last.x,delta=E.map((v,i)=>v-X[i]);
 if(c>100)delta[0]=-delta.slice(1).reduce((sum,x,i)=>sum+x*F[i+1],0);
 const dx=Math.max(...delta.map((v,i)=>Math.abs(v-delta[0]*F[i]/F[0]))),dk=Math.max(...K.map((v,i)=>Math.abs(v-F[i])));
 rows.push({t,a,dx,dk,F,K,X,n:r.transitions});
}
gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(fb);gl.deleteTexture(tex);d.setSettings({debug:0});
const fail=rows.filter(r=>r.dx>.005||r.dk>.005*Math.max(1,Math.abs(r.F[0]))||!isFinite(r.dx));
return {n:rows.length,skips,fail:fail.length,large:fail.sort((a,b)=>b.dk-a.dk).slice(0,5),maxX:Math.max(...rows.map(r=>r.dx)),maxK:Math.max(...rows.map(r=>r.dk)),gl:gl.getError(),s:d.getState().settings.budget}
},c);console.log('optics',JSON.stringify(test))

