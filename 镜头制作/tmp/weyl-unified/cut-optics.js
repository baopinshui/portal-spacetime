const out=await ev(()=>{
 const d=portalDebug,gl=d.gl;d.setPaused(true);
 const ext=gl.getExtension('EXT_color_buffer_float'),tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,1920,1080);
 const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);
 const sample=i=>{const a=new Float32Array(4);d.setSettings({debug:i});d.renderOnce({size:[1921,1081],rect:[960,540,1,1],origin:[0,0]});gl.readPixels(960,540,1,1,gl.RGBA,gl.FLOAT,a);return [...a]};
 const rows=[];document.getElementById('showPairs').click();const base=d.getState();
 for(const key of ['pairs','twow','skew','pulse','tilt']){
 const doc=structuredClone(base);doc.objects=[];doc.settings.shiftCutoff=false;doc.settings.transferEnabled=true;
 const m=doc.mouths;
 if(key==='twow'){m[1].weylScale=.65;m[1].velocity=[0,0,.07];m[2].weylScale=.34;}
 if(key==='pulse'){m[0].pulse=m[1].pulse={amplitude:.08,period:15,phase:0};}
 if(key==='skew')m[2].velocity=[.04,0,.18];
 if(key==='tilt'){m[0].motion={mode:'loop',keys:[0,1,0,-1,0].map((v,i)=>({tau:2*i,a:[0,0,0],omega:[0,.075*v,0]}))};m[1].motion=structuredClone(m[0].motion);}
 d.setScene(doc);
 for(const [x,t,w] of [[1.38,-4,0],[1.38,1,0],[1.38,8,0],[1.86,-.8,0],[1.86,-2,.25],[1.69,-4,.43],[1.38,8,-.32]]){
  const q=[-2.6+x,x===1.38?.19:0,-.65],u=w?Math.sqrt(1-w*w):1;
  const start={mode:'static',state:{chart:0,q},coordinateTime:t,forward:[w,0,u],up:[0,1,0]};d.setCamera(start);
  const X=sample(6),K=sample(7),st=sample(5);
  const g=d.geometry;
  const r=g.advance4({chart:0,q},t,[-1,w,0,u],20,[[1,0,0,0]]);
  const E=[r.time-t,...r.state.q],F=r.k.map(v=>v/(r.state.ruler||1)),dx=E.map((v,j)=>v-X[j]);
  const errK=Math.max(...K.map((v,i)=>Math.abs(v-F[i]))),errX=Math.max(...dx.map((v,i)=>Math.abs(v-dx[0]*K[i]/K[0])));
  rows.push({key,x,t,w,r:r.ok,status:st[0]*255,n:r.transitions,errK,errX,K,X,F,E,gl:gl.getError()});
 }
 }
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(fb);gl.deleteTexture(tex);return rows;
});
console.log('results',out.length,out.filter(r=>r.errK>.003||r.errX>.005||!r.r||r.status||r.gl).length);
console.log(JSON.stringify(out.filter(r=>r.errK>.003||r.errX>.005||!r.r||r.status||r.gl).slice(0,3)),JSON.stringify(out[0]));fs.writeFileSync(path.join(__dirname,f+'-cut-optics.json'),JSON.stringify(out,null,2));
