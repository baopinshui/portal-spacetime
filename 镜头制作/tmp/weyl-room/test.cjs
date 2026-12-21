const assert=require('node:assert/strict'),fs=require('fs'),path=require('path');
module.exports=async(page,shot)=>{
 const result=await page.evaluate(()=>{
 const A=window.WeylRoom;
 const a=A.begin(),start=A.step(1),q=A.state();
 const lap=sg=>{const s=A.begin(0,{orbit:sg});const r=Math.hypot(...s.eye.slice(0,2));
   const sec=r*2*Math.PI/3.6*Math.expm1(sg*Math.LN2)/(sg*Math.LN2);for(let k=0;k<Math.floor(60*sec);k++)A.step();
   const end=A.step(sec-Math.floor(60*sec)/60+1e-8);
   return [end.scale,Math.hypot(...add(end.eye,s.eye,-1)),end.watch,end.time];};
 const pos=lap(1),neg=lap(-1);
 A.begin(0);const up=[0,Math.cos(deskView.pitch),Math.sin(deskView.pitch)];
 const top=A.step(2,up);const down=A.step(3,up.map(v=>-v));
 const poses=Array.from({length:6},(_,k)=>A.begin(k));
 A.begin(0,{free:true});const fly=A.step(.4);
 A.begin();const id=A.renderFrame(31,336).image;A.renderFrame(65,448,{spacelike:true});
 const identical=A.renderFrame(31,336).image===id;
 const coords=[1,-3,2],T=A.deskTransform();const roundtrip=Math.hypot(...add(coords,T.local(T.world(coords)),-1));
 return {start,a,pos,neg,top:top.eye,down:down.eye,poses:poses.map(v=>v.eye),fly:fly.p,identical,roundtrip,mesh:A.mesh};
 });
 fs.writeFileSync(path.join(__dirname,'state.json'),JSON.stringify(result,null,2));
 console.log(JSON.stringify({scale:[result.pos,result.neg],bounds:[result.top[2],result.down[2]],repeat:result.identical,fly:result.fly,rt:result.roundtrip}));
 assert.ok(result.identical && result.start.time===1&&result.start.watch===1&&result.roundtrip<1e-12);
 assert.ok(Math.abs(result.pos[0]-.5)<1e-11&&Math.abs(result.neg[0]-2)<1e-11&&result.pos[1]<1e-8&&result.neg[1]<1e-8);
 assert.ok(result.top[2]===7.9999&&result.down[2]===.0001);
 assert.ok(result.poses.every(v=>v[2]>0&&v[2]<8)&&Math.hypot(...result.fly)>0);
 assert.ok(result.mesh.minZ>=-1e-6&&result.mesh.maxZ<8&&result.mesh.minR>1&&result.mesh.maxR<9);
 const stats=await page.evaluate(()=>{
 if(!gl.getExtension('EXT_color_buffer_float'))throw Error('float target unavailable');
 const original=program;
 const src=$('ray').textContent.split('void main(){')[0]+'void main(){Hit h=trace(eye,basis[2]);color=vec4(h.p,float(h.id));}';
 const probe=build(src);bind(probe);gl.uniform1i(gl.getUniformLocation(probe,'seatRoot'),WeylRoom.mesh.seatRoot);gl.uniform1i(gl.getUniformLocation(probe,'tri'),1);gl.uniform1i(gl.getUniformLocation(probe,'nodes'),0);
 gl.activeTexture(gl.TEXTURE8);const target=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,target);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,1,1,0,gl.RGBA,gl.FLOAT,null);
 const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,target,0);
 if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('FBO');
 const out=[];
 function ray(o,label){const v=filmView(0,1,1,o);drawView(1,1,v);const px=new Float32Array(4);
 gl.readPixels(0,0,1,1,gl.RGBA,gl.FLOAT,px);out.push({label,eye:v.eye,dir:v.basis.slice(-3),p:v.p,space:v.spacelike,hit:[...px]});}
 for(const spacelike of [false,true]){
    const opts={spacelike,up:[0,1,0]};
    ray({...opts,eye:[4,0,2],target:[4,0,10]},'top');
    ray({...opts,eye:[4,0,7],target:[4,0,-1]},'floor');
    ray({...opts,eye:[4,0,4],target:[7,0,4]},'wall');
    ray({...opts,eye:[4,0,4],target:[0,0,4]},'post');
    ray({...opts,eye:[4,0,4],target:[0,0,4],pillar:false},'across');
    for(const x of [-4,-2,0,2,4]){
       const eye=placed.world([x*.5,-12,5.5]),goal=placed.world([x,1,.026]);
       ray({eye,target:goal,spacelike,quality:.55},'mat');
       ray({eye,target:goal,spacelike,quality:.55,p:[.12,.052,.033]},'mat-flight');
    }
 }
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.deleteFramebuffer(f);gl.deleteTexture(target);gl.deleteProgram(probe);bind(original);
 if(gl.getError())throw Error('probe GL error');return out;
 });
 fs.writeFileSync(path.join(__dirname,'probe.json'),JSON.stringify(stats,null,2));
 console.log('hits',stats.map(v=>v.hit[3]).join(' '));
 for(const a of stats)if(!a.label.startsWith('mat'))assert.equal(a.hit[3],{top:2,floor:1,wall:3,post:4,across:3}[a.label]);else assert.ok(a.hit[3]>=5,a.label);
};