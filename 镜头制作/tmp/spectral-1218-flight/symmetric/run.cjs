const fs=require('fs'),path=require('path');
let src=fs.readFileSync(path.resolve(__dirname,'../src/render.cjs'),'utf8')
.replace("'build.py','gpu'","'build_symmetric.py'")
.replace('d.setCamera(cameraAt(t,c));d.renderOnce();',`d.setCamera(cameraAt(t,c));
  // Four independent null geodesics per output pixel. Resolve on the
  // GPU before readback, preserving the exact pose and time of each frame.
  const g=d.gl,w=g.drawingBufferWidth,h=g.drawingBufferHeight;
  if(w!==1920||h!==1080)throw Error('wrong frame size');
  if(!window.flightBuffer){
    const r=g.createRenderbuffer();
    g.bindRenderbuffer(g.RENDERBUFFER,r);
    g.renderbufferStorage(g.RENDERBUFFER,g.RGBA8,2*w,2*h);
    window.flightBuffer=g.createFramebuffer();
    g.bindFramebuffer(g.FRAMEBUFFER,window.flightBuffer);
    g.framebufferRenderbuffer(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.RENDERBUFFER,r);
    if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('4K framebuffer failed');
  }
  g.bindFramebuffer(g.FRAMEBUFFER,window.flightBuffer);g.viewport(0,0,2*w,2*h);
  d.renderOnce({size:[2*w,2*h],origin:[0,0],rect:[0,0,2*w,2*h]});
  if(g.getParameter(g.DRAW_FRAMEBUFFER_BINDING)!==window.flightBuffer||g.getParameter(g.VIEWPORT)[2]!==2*w)throw Error('lost target or viewport');
  g.bindFramebuffer(g.DRAW_FRAMEBUFFER,null);g.viewport(0,0,w,h);
  g.blitFramebuffer(0,0,2*w,2*h,0,0,w,h,g.COLOR_BUFFER_BIT,g.LINEAR);
  g.bindFramebuffer(g.READ_FRAMEBUFFER,null);`)
.replace("[-10,-7,-5,-2,-.3,0,.3,2,5,8,10, -8.5]","[-16,-11,-7,-3,-.25,.25,4,8,15,26,46,83]")
.replace("const output='../'+(c===299792458?'真实':'低')+'光速_'+c+'米每秒.mp4';","const output='../对称自穿_5倍速_'+(c===299792458?'真实':'低')+'光速_'+c+'米每秒.mp4';")
.replace('for(let j=0;j<=1200;j++){','for(let j=0;j<1200;j++){')
.replace('frame((j-600)/60,j%60===0||Math.abs(j-600)===18','frame((j+.5)/12-16,j%30===0||Math.abs(j-191.5)<2')
.replace('if(errors.length)console.log','if(errors.some((n,i)=>i>0&&n>0))console.log');
if(process.argv.includes('tail')){
  src=src.replace('for (const c of [1.5,299792458])','for (const c of [1.5])')
    .replace('[-16,-11,-7,-3,-.25,.25,4,8,15,26,46,83]','[84,88,92,96,100,104,110,126,150,180,228,284]')
    .replace("const output='../对称自穿_5倍速_'+(c===299792458?'真实':'低')+'光速_'+c+'米每秒.mp4';","const output='retreat.mp4';")
    .replace('for(let j=0;j<1200;j++){','for(let j=0;j<600;j++){')
    .replace('(j+.5)/12-16,j%30===0||Math.abs(j-191.5)<2','84+(j+.5)/3,j%30===0||j<3');
}
eval(src);
