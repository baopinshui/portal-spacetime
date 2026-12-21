const fs=require("fs"),path=require("path"),cp=require("child_process");
process.chdir(__dirname);
const req=id=>require(path.resolve(path.dirname(process.execPath),'../node_modules',id));
const {chromium}=req("playwright"),sharp=req("sharp");
const argv=process.argv.slice(2),movie=argv.includes("movie");
const text=f=>fs.readFileSync(f,'utf8');
const source=text('../../../portal_realtime_v3_3.html').split('<script id="passageShader"')[1].split('</script>')[0];
function fragment(start,end){
 const a=source.indexOf(start),b=source.indexOf(end,a+1);
 if(a<0||b<0)throw Error(start);
 return source.slice(a,b);
}
const shader=text('flight.frag').replace('// V33_OPTICS',[
 fragment('vec3 displayCurve(', 'vec3 boxChecker('),
 fragment('float frequencyFade(', 'vec3 mouthVelocity('),
 fragment('vec3 WavelengthToRgb(', '// Traversal records')
].join('\n'));
function setup(fragment,W,H,multi,N,sub){
 const canvas=document.getElementById('flight');
 canvas.width=W;canvas.height=H;
 const gl=canvas.getContext('webgl2',{alpha:false,depth:false,antialias:false,preserveDrawingBuffer:true});
 const vendor=gl.getExtension('WEBGL_debug_renderer_info');
 const device=gl.getParameter(vendor.UNMASKED_RENDERER_WEBGL);
 if(!device.includes('Vulkan')||device.includes('SwiftShader'))throw Error(device);
 const prog=gl.createProgram();
 function compile(type,str){
    const s=gl.createShader(type);
    gl.shaderSource(s,str);gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(prog,s);
 }
 compile(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.); }');
 compile(gl.FRAGMENT_SHADER,fragment);gl.linkProgram(prog);
 if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
 gl.useProgram(prog);
 const loc=k=>gl.getUniformLocation(prog,k);
 const int=(k,v)=>gl.uniform1i(loc(k),v),flt=(k,v)=>gl.uniform1f(loc(k),v);
 const w=W*multi,h=H*multi;
 gl.uniform2f(loc("screenSize"),w,h);flt('tanF',SPREAD);int('width',N);
 const buffer=gl.createFramebuffer(),rgb=gl.createRenderbuffer();
 gl.bindRenderbuffer(gl.RENDERBUFFER,rgb);
 gl.renderbufferStorage(gl.RENDERBUFFER,gl.RGBA8,w,h);
 gl.bindFramebuffer(gl.FRAMEBUFFER,buffer);
 gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.RENDERBUFFER,rgb);
 if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('framebuffer');
 for(let j=0;j<2;j++){
   const tex=gl.createTexture();
   gl.activeTexture(gl.TEXTURE0+j);
   gl.bindTexture(gl.TEXTURE_2D,tex);
   gl.texStorage2D(gl.TEXTURE_2D,1,j?gl.RGBA32F:gl.R32F,j?CEILING+RIGHT+2:N,j?1:CEILING+RIGHT+2);
   for(const a of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,a,gl.NEAREST);
   int(j?'cellTable':'distTable',j);
 }
 window.paint=(moment,diag)=>{
   const p=BEGIN-moment;
   flt('p',p);flt('carrier',radiusAt(p));int('diagnostics',diag?1:0);
   let log=null;
   if(p>0){
     const {info,tex,count,last,pc,zcam}=table(p,N,sub);
     int('rows',count);int('last',last);
     gl.activeTexture(gl.TEXTURE0);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,N,count+1,gl.RED,gl.FLOAT,tex);
     gl.activeTexture(gl.TEXTURE1);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,count,1,gl.RGBA,gl.FLOAT,info);
     log=[p,pc,zcam,last];
   }
   gl.bindFramebuffer(gl.FRAMEBUFFER,buffer);gl.viewport(0,0,w,h);
   gl.drawArrays(gl.TRIANGLES,0,3);
   if(diag){
     const pix=new Uint8Array(w*h*4);gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,pix);
     let count=0;for(let i=0;i<pix.length;i+=4)if(pix[i])count++;
     return {count,log};
   }
   gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,null);
   gl.blitFramebuffer(0,0,w,h,0,0,W,H,gl.COLOR_BUFFER_BIT,gl.LINEAR);
   gl.bindFramebuffer(gl.READ_FRAMEBUFFER,null);
   const err=gl.getError();
   if(err!==gl.NO_ERROR||gl.isContextLost())throw Error('GL '+err);
   return canvas.toDataURL('image/jpeg',.988).split(',')[1];
 };
 return device;
}
const times=argv.filter(k=>k.startsWith('times=')).map(k=>k.slice(6).split(',').map(Number))[0]||
 [0,6,9,11,13,14,15,17,20,23,27,31,34,38,41,43,44.96,45.04,48,54,60,68,82,99];
async function main(){
 const web=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--no-sandbox','--disable-software-rasterizer','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows']});
 try {
 const page=await web.newPage({viewport:{width:1920,height:1080}});
 page.on('pageerror',e=>console.error('error',String(e)));
 await page.setContent('<canvas id="flight"></canvas>');
 await page.addScriptTag({content:text('rays.js')});
 const quality=movie||argv.includes('full');
 const cfg=quality?[1920,1080,2,8192,320]:[960,540,1,4096,96];
 console.log(await page.evaluate('('+setup.toString()+')('+[shader,...cfg].map(v=>JSON.stringify(v)).join(',')+')'));
 const frame=(t,diag=false)=>page.evaluate(([t,diag])=>window.paint(t,diag),[t,diag]);
 if(!movie){
   const tiles=[];let k=0;
   for(const t of times){
     const {count,log}=await frame(t,true);console.log('physical time',t,'errors',count,log||'');
     const img=Buffer.from(await frame(t),'base64');
     tiles.push({input:await sharp(img).resize(400,225).png().toBuffer(),left:k%4*400,top:Math.floor(k++/4)*225});
   }
   await sharp({create:{channels:3,width:1600,height:Math.ceil(k/4)*225,background:'black'}}).composite(tiles).jpeg({quality:96}).toFile('check.jpg');
   return;
 }
 const ff=cp.execFileSync('python',['-B','-c','import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())'],{encoding:'utf8'}).trim();
 const output=path.resolve('../稳恒反传送门_缩小自穿恢复普通构型_5倍速.mp4');
 const enc=cp.spawn(ff,['-nostdin','-hide_banner','-loglevel','error','-y','-f','image2pipe','-vcodec','mjpeg','-framerate','60','-i','pipe:0','-an','-vf','scale=in_range=full:out_range=limited:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','veryfast','-crf','14','-threads','6','-movflags','+faststart',output],{stdio:['pipe','ignore','inherit'],windowsHide:true});
 const done=new Promise(resolve=>enc.on('close',resolve)),start=Date.now();
 try{
  for(let j=0;j<1200;j++){
    const t=(j+.5)/12;
    if(j%48===0||Math.abs(j-539.5)<3){const v=await frame(t,true);if(v.count)throw Error('invalid ray '+j+' '+v.count);}
    let buf=Buffer.from(await frame(t),'base64');
    if(!enc.stdin.write(buf))await new Promise(r=>enc.stdin.once('drain',r));
    if(!(j%60))console.log('frame',j,(Date.now()-start)/1000);
  }
 }finally{enc.stdin.end()}
 if(await done)throw Error('encoding error');
 console.log('done',output);
 }finally{await web.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
