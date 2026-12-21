// Run with no options for a contact sheet, or with 'movie' for both views.
const fs=require('fs'),path=require('path'),cp=require('child_process');
process.chdir(__dirname);
const req=n=>require(path.resolve(path.dirname(process.execPath),'../node_modules',n));
const {chromium}=req('playwright'),sharp=req('sharp');
const source=f=>fs.readFileSync(f,'utf8');
const original=source('../../../portal_realtime_v3_3.html').split('<script id="passageShader"')[1].split('</script>')[0];
function grab(start,end){
  const a=original.indexOf(start),b=original.indexOf(end,a);
  if(a<0||b<0)throw Error(start);
  return original.slice(a,b);
}
const {state}=require('./scenario.cjs');
const src=source('../inverse/flight.frag');
const shared=src.slice(0,src.indexOf('float stepTime('))
  .replace(/uniform float p,carrier,tanF;[\s\S]*?uniform bool diagnostics;/,'uniform float tanF;uniform bool diagnostics;')
  .replace(/const float c=299792458\.,[\s\S]*?vec3 unit/,'const float c=299792458.;\nvec3 unit')
  +src.slice(src.indexOf('const vec3 sunDir'),src.indexOf('bool fault=false;'));
const shader=shared.replace('// V33_OPTICS',[
  grab('vec3 displayCurve(','vec3 boxChecker('),
  grab('float frequencyFade(','vec3 mouthVelocity('),
  grab('vec3 WavelengthToRgb(','// Traversal records')
].join('\n'))+source('trace.frag');
const cut=path.resolve('../../../剪辑/场景模板/分屏/分割线.py');
const divider=JSON.parse(cp.execFileSync('python',['-B','-c',[
  'import json,runpy,sys',
  'draw=runpy.run_path(sys.argv[1])["divider"]',
  'print(json.dumps([list(draw(960,1080,i)[0].crop((0,0,5,1)).tobytes()) for i in range(18)]))'
].join(';'),cut],{encoding:'utf8'}));
const ff=cp.execFileSync('python',['-B','-c','import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())'],{encoding:'utf8'}).trim();
const args=process.argv.slice(2),movie=args.includes('movie');
function boot({shader,divider}){
  const W=1920,H=1080,w=2*W,h=2*H;
  const layer=document.createElement('canvas');layer.width=W;layer.height=H;
  const output=document.querySelector('#output');output.width=W;output.height=H;
  const ctx=output.getContext('2d',{alpha:false});
  const gl=layer.getContext('webgl2',{alpha:false,depth:false,antialias:false,preserveDrawingBuffer:true});
  const device=gl.getParameter(gl.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
  if(!device.includes('Vulkan')||device.includes('SwiftShader'))throw Error(device);
  const program=gl.createProgram();
  function compile(kind,code){
    const s=gl.createShader(kind);gl.shaderSource(s,code);gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(program,s);
  }
  compile(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.); }');
  compile(gl.FRAGMENT_SHADER,shader);gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const loc=k=>gl.getUniformLocation(program,k);
  const at={};for(const k of ['screenSize','splitView','tanF','eye','body','other','look','bank','delayRate','pocket','mateInQ','diagnostics'])at[k]=loc(k);
  const fb=gl.createFramebuffer(),rgb=gl.createRenderbuffer();
  gl.bindRenderbuffer(gl.RENDERBUFFER,rgb);
  gl.renderbufferStorage(gl.RENDERBUFFER,gl.RGBA8,w,h);
  gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
  gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.RENDERBUFFER,rgb);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('4K target');
  gl.uniform2f(at.screenSize,w,h);
  const strips=divider.map(arr=>{
    const sheet=document.createElement('canvas');sheet.width=5;sheet.height=1;
    sheet.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(arr),5,1),0,0);
    return sheet;
  });
  function annotate(frame,seconds,pace,inside){
    ctx.save();ctx.imageSmoothingEnabled=false;
    ctx.drawImage(strips[Math.min(frame,17)],958,0,5,H);
    ctx.lineJoin='round';ctx.lineWidth=3.6;ctx.strokeStyle='rgba(12,17,24,.85)';
    function label(x,y,text,fill,font){
      ctx.font=font;ctx.fillStyle=fill;ctx.strokeText(text,x,y);ctx.fillText(text,x,y);
    }
    for(const i of [0,1]){
      const x=26+960*i,col=i?'#ffbe68':'#85e6ff';
      label(x,51,i?'＋':'−',col,'bold 34px "Microsoft YaHei"');
      label(x+36,50,i?'沿轴向右':'沿轴向左','white','bold 24px "Microsoft YaHei"');
    }
    label(26,H-28,(inside?'口袋':'外部')+'    '+(seconds<0?'交会前 ':'交会后 ')+Math.abs(seconds).toFixed(1)+' s     ×'+Number(pace.toFixed(1)),'white','bold 23px "Microsoft YaHei"');
    ctx.restore();
  }
  window.renderView=(frame,split,debug,shot,still=false)=>{
    const {t,pace,x,z,body,other,v,bank,q,mate,yaw,fov}=shot;
    const a=Math.PI*yaw/180;
    gl.uniform1i(at.splitView,split?1:0);gl.uniform1i(at.pocket,q?1:0);
    gl.uniform1i(at.mateInQ,mate>=0?1:0);gl.uniform1f(at.delayRate,v);
    gl.uniform3f(at.eye,x,0,z);gl.uniform1f(at.bank,bank);
    gl.uniform4fv(at.body,body);gl.uniform4fv(at.other,other);
    gl.uniform2f(at.look,Math.cos(a),Math.sin(a));
    gl.uniform1f(at.tanF,Math.tan(fov*Math.PI/360));gl.uniform1i(at.diagnostics,debug?1:0);
    gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.viewport(0,0,w,h);gl.drawArrays(gl.TRIANGLES,0,3);
    if(debug){
      const px=new Uint8Array(w*h*4);
      gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,px);
      let bad=0;for(let j=0;j<px.length;j+=4)if(px[j])bad++;
      if(bad)throw Error('invalid samples '+frame+' '+bad);
      return [frame,t.toFixed(3),q?'Q':'O',x.toFixed(2),z.toFixed(2),bad].join(' ');
    }
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,null);
    gl.blitFramebuffer(0,0,w,h,0,0,W,H,gl.COLOR_BUFFER_BIT,gl.LINEAR);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER,null);
    if(gl.isContextLost()||gl.getError()!==gl.NO_ERROR)throw Error('WebGL error');
    ctx.drawImage(layer,0,0);
    if(split)annotate(frame,t,pace,q);
    return output.toDataURL(still?'image/png':'image/jpeg',.99).split(',')[1];
  };
  return device;
}
const outputNames=['单侧稳恒_普通门自穿与门列拉远_20秒.mp4','单侧稳恒_轴向同步对照_20秒.mp4'];
const pathFrames=[0,43,100,144,245,298,377,449,493,517,527,528,555,605,664,751,798,837,872,911,912,989,1097,1199];
const axisFrames=[0,55,132,287,414,512,527,528,575,685,898,1199];
async function run(){
  const web=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--no-sandbox','--disable-software-rasterizer','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows']});
  try{
    const page=await web.newPage({viewport:{width:1920,height:1080}});
    await page.setContent('<canvas id="output"></canvas>');
    console.log(await page.evaluate(boot,{shader,divider}));
    const frame=(j,s,debug=false,still=false)=>page.evaluate(a=>window.renderView(...a),[j,s,debug,state((j+.5)/60,s),still]);
    if(!movie){
      const tiles=[],split=args.includes('split'),frames=split?axisFrames:pathFrames;
      const cols=split?3:4;
      for(const j of frames){
        console.log(await frame(j,split,true));
        const buf=Buffer.from(await frame(j,split),'base64'),i=tiles.length;
        tiles.push({input:await sharp(buf).resize(416,234).png().toBuffer(),left:i%cols*416,top:Math.floor(i/cols)*234});
      }
      await sharp({create:{channels:3,width:cols*416,height:Math.ceil(tiles.length/cols)*234,background:'black'}}).composite(tiles).jpeg({quality:96}).toFile(split?'check-s.jpg':'check-m.jpg');return;
    }
    for(const split of [false,true]){
      if(args.includes('single')&&split||args.includes('split')&&!split)continue;
      const file=path.resolve('..',outputNames[Number(split)]);
      const proc=cp.spawn(ff,['-nostdin','-hide_banner','-loglevel','error','-y','-f','image2pipe','-vcodec','mjpeg','-framerate','60','-i','pipe:0','-an','-vf','scale=in_range=full:out_range=limited:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','veryfast','-crf','14','-threads','6','-movflags','+faststart',file],{stdio:['pipe','ignore','inherit'],windowsHide:true});
      const end=new Promise(resolve=>proc.on('close',resolve)),start=Date.now();
      try{
        for(let j=0;j<1200;j++){
          if(j%60===0||[526,527,528,529,911,912,1199].includes(j))await frame(j,split,true);
          const buf=Buffer.from(await frame(j,split),'base64');
          if(!proc.stdin.write(buf))await new Promise(r=>proc.stdin.once('drain',r));
          if(!(j%240))console.log('frame',j,(Date.now()-start)/1000);
        }
      }finally{proc.stdin.end()}
      if(await end)throw Error('encoder');
      console.log('complete',file);
    }
  }finally{await web.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1});
