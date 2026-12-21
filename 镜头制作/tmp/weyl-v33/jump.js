const results=await ev(async()=>{
 const d=portalDebug,cam=d.camera,g=d.gl,W=512,H=288;
 const raf=()=>new Promise(resolve=>requestAnimationFrame(resolve));
 const press=(code,down)=>window.dispatchEvent(new KeyboardEvent(down?'keydown':'keyup',{code}));
 const pix=()=>{
  d.renderOnce({size:[W,H],origin:[0,0],rect:[0,0,W,H]});
  const a=new Uint8Array(W*H*4);g.readPixels(0,0,W,H,g.RGBA,g.UNSIGNED_BYTE,a);return a;
 };
 const cmp=(p,q)=>{
  let a=0,f=0,m=0;
  for(let i=0;i<p.length;i+=4){
   let e=0;for(let j=i;j<i+3;j++)e+=Math.abs(p[j]-q[j]);a+=e;if(e>3*8)f++;m=Math.max(m,e/3);
  }
  return [+((a/(W*H*3)).toFixed(4)),+(100*f/(W*H)).toFixed(3),Math.round(m)];
 };
 const stats=[];
 for(const [kind,r,y,z,t,dir] of [
 ['B',1,.31,-.68,-13.98,[-1,-.12,-.084]],
 ['A',2,.36,.58,-13.98,[-1,-.13,.055]],
 ['cap',0,0,1,0,[.1,.05,1]],
 ['B back',1,.27,-.67,-13.98,[1,-.13,.07]],
 ['B rim',1.02,0,-1.398,-13.98,[-1,0,0]],
 ['B shift',1,.21,-.76,-13.98,[-1,-.08,-.105]]
 ]){
  weyl.seek(t);d.setSettings({keySmoothing:0,mouseSmoothing:0,rayMode:0,colorShift:kind==='B shift',doppler:kind==='B shift'});
  const q=[Math.sqrt(r*r-y*y)-1e-5*dir[0],y,z-1e-5*dir[2]];
  d.setCamera({chart:0,q,mode:'static',coordinateTime:t,forward:dir});cam.speed=.005;
  await raf(); await raf();const A=pix(),orig=d.getState().camera;
  press('KeyW',true);await raf();press('KeyW',false);const B=pix(),mid=d.getState().camera;
  await raf();const C=pix();
  stats.push({kind,diff:cmp(A,B),idle:cmp(B,C),b:mid.beta,s:mid.chartScale,t:mid.coordinateTime,trans:mid.transitions,fr:mid.frozen});
 }
 return {stats,err:g.getError()};
});
console.log(results.stats.map(r=>JSON.stringify(r)).join('\n'),results.err);fs.writeFileSync(path.join(here,'jump-'+(process.argv[3]||'results')+'.json'),JSON.stringify(results,null,1));
