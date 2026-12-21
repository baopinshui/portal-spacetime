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
 const reports=[],pics=[],data=[];
 for(const [n,forward] of [[5,[-.233,-.048,1]],[5,[.233,-.048,-1]],[5,[-1,-.05,-.03]],[-5,[-.233,-.048,1]],[5,[-.233,-.048,1]]]){
 pose(n,forward);
 let report={n,forward,U:d.camera.U,E:d.camera.E,seq:[]};
 for(let rayMode of [1,0]){
  const a=image(8,{rayMode,colorShift:false,doppler:false}),b=image(7),p=image(0),c=image(6),s=image(0,{colorShift:true,doppler:true});
  let idx=(i,j=118)=>4*(i+j*w),sig={},line=[];
  for(let k=0;k<a.length;k+=4)sig[a[k+3]]=(sig[a[k+3]]||0)+1;
  for(const x of [30,80,130,158,169,173,180,193,210,239,280,320,370,430]){
   let l=idx(x);line.push([x,a[l+3],a[l],a[l+1],+(-1/b[l]).toPrecision(3),...Array.from(c.slice(l,l+4)).map(x=>+x.toFixed(2))]);
  }
  report.seq.push({rayMode,sig,line});
  if(reports.length===0||reports.length===1||reports.length===2)pics.push([reports.length+'-'+rayMode,Array.from(p.filter((_,i)=>i%4!==3).map(x=>Math.round(x*255)))]);
 }
 reports.push(report);
 if(reports.length===4)break;
 }
 g.bindFramebuffer(g.FRAMEBUFFER,null);return {reports,pics}
});fs.writeFileSync(path.join(here,'why.json'),JSON.stringify(test.reports,null,2));
for(const [n,pic] of test.pics)await sharp(Buffer.from(pic),{raw:{width:478,height:237,channels:3}}).flip().png().toFile(path.join(here,'why'+n+'.png'));
for(const r of test.reports)console.log(r.forward,r.U,r.seq.map(v=>v.sig));
console.log(test.reports[0].seq[1].line)
