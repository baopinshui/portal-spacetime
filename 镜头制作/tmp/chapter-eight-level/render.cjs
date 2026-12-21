// Reuse the preceding camera's exact room, contact maps and family of initial ray tangents.
const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
(async()=>{
  const [dir='full',spec='673:859',w='1920',scale='2']=process.argv.slice(2);
  const frames=JSON.parse(fs.readFileSync('samples.json','utf8'));
  const [a,b]=spec.split(':').map(Number);
  const list=spec.includes(':')?Array.from({length:b-a},(_,i)=>a+i):spec.split(',').map(Number);
  const width=+w,ss=+scale;
  fs.mkdirSync(dir,{recursive:true});
  const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,
    args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
  try {
    const page=await browser.newPage({viewport:{width:960,height:540}});
    page.on('pageerror',e=>console.error(e.message.slice(0,700)));
    page.setDefaultNavigationTimeout(120000);await page.goto(pathToFileURL(path.resolve(__dirname,'room.html')).href+'?render=1');
    await page.waitForFunction(()=>!!window.WeylRoom,{},{timeout:20000});
    const gpu=await page.evaluate(()=>{
      const gl=document.getElementById('room').getContext('webgl2');
      return gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
    });
    if(!gpu.includes('Vulkan'))throw Error(gpu);
    console.log(gpu);
    const t0=Date.now();
    let count=0;
    for(const k of list) {
      if(k<101)throw Error('Use the approved opening frames for 0..100');const file=path.join(dir,String(k).padStart(3,'0')+'.png');
      if(fs.existsSync(file))continue;
      for (const n of new Set(frames[k].map(o=>o.outside).filter(n=>n!=null))){
        const p=path.resolve(process.argv[6]||"beyond",String(n).padStart(3,"0")+".png");
        for(let tries=0;!fs.existsSync(p)&&tries<480;tries++)await new Promise(ok=>setTimeout(ok,500));
      }
      const remote=frames[k].map((o,i)=>o.outside!=null&&i%5===0?'data:image/png;base64,'+fs.readFileSync(path.resolve(process.argv[6]||"beyond",String(o.outside).padStart(3,"0")+".png")).toString("base64"):null);
      const data=await page.evaluate(async ({k,width,ss,samples,remote})=>{
        const gl=document.getElementById('room').getContext('webgl2');
        const w=width,h=w*9/16;
        // Resolve all camera exposures on the GPU, with one readback per output frame.
        if(!window.resolvePass){
          const unit=gl.getParameter(gl.MAX_COMBINED_TEXTURE_IMAGE_UNITS)-1;
          const save=gl.getParameter(gl.ACTIVE_TEXTURE);
          gl.activeTexture(gl.TEXTURE0+unit);
          const tex=gl.createTexture();
          gl.bindTexture(gl.TEXTURE_2D_ARRAY,tex);
          gl.texStorage3D(gl.TEXTURE_2D_ARRAY,1,gl.RGBA8,w,h,55);
          gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
          gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
          gl.activeTexture(save);
          const fb=gl.createFramebuffer();
          const pr=gl.createProgram();
          for(const [t,src] of [[gl.VERTEX_SHADER,'#version 300 es\nvoid main(){gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.);}'],
          [gl.FRAGMENT_SHADER,'#version 300 es\nprecision highp float; uniform highp sampler2DArray views; uniform int n; out vec4 col;void main(){vec3 a=vec3(0.);for(int i=0;i<n;++i)a+=texelFetch(views,ivec3(ivec2(gl_FragCoord.xy),i),0).rgb;col=vec4(a/float(n),1.);}']]){
            const sh=gl.createShader(t);gl.shaderSource(sh,src);gl.compileShader(sh);
            if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));
            gl.attachShader(pr,sh);gl.deleteShader(sh);
          }
          gl.linkProgram(pr);if(!gl.getProgramParameter(pr,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(pr));
          const out=document.createElement('canvas');out.width=w;out.height=h;
          const ctx=out.getContext('2d',{alpha:false});
          window.resolvePass={pr,fb,tex,ctx,out,unit,un:gl.getUniformLocation(pr,'n'),uv:gl.getUniformLocation(pr,'views')};
        }
        const {pr,fb,tex,ctx,out,unit,un,uv}=window.resolvePass;
        for(let i=0;i<samples.length;i++){
          if(!window.sceneTex||remote[i]){
            const a=gl.getParameter(gl.ACTIVE_TEXTURE);gl.activeTexture(gl.TEXTURE12);
            window.sceneTex??=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,window.sceneTex);
            gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
            gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
            gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
            gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
            if(remote[i]){
              const img=new Image();img.src=remote[i];await img.decode();
              gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
            }else gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([0,0,0,255]));
            gl.activeTexture(a);
          }
          WeylRoom.frame(k,w*ss,{...samples[i],ss:1});
          gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,fb);
          gl.framebufferTextureLayer(gl.DRAW_FRAMEBUFFER,gl.COLOR_ATTACHMENT0,tex,0,i);
          gl.blitFramebuffer(0,0,w*ss,h*ss,0,0,w,h,gl.COLOR_BUFFER_BIT,gl.LINEAR);
          gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,null);
        }
        const scene=gl.getParameter(gl.CURRENT_PROGRAM);
        gl.useProgram(pr);gl.uniform1i(uv,unit);gl.uniform1i(un,samples.length);
        gl.viewport(0,0,w,h);gl.drawArrays(gl.TRIANGLES,0,3);
        gl.useProgram(scene);
        if(gl.getError()||gl.isContextLost())throw Error('WebGL at '+k);
        ctx.drawImage(gl.canvas,0,h*(ss-1),w,h,0,0,w,h); if(gl.isContextLost())throw Error('lost during readback '+k);
        return out.toDataURL().split(',')[1];
      },{k,width,ss,samples:frames[k],remote});
      fs.writeFileSync(file+'.partial',Buffer.from(data,'base64'));
      fs.renameSync(file+'.partial',file);
      if(++count)console.log(k,Date.now()-t0);
    }
  }finally{await browser.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,1200));process.exitCode=1})

