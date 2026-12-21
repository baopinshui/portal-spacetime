const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
const read=n=>JSON.parse(fs.readFileSync(n,'utf8').replace(/^\uFEFF/,''));
const log=x=>{console.log(x);};
const sleep=t=>new Promise(r=>setTimeout(r,t));
const work=path.resolve('frames');

// Static coaxial gluing charts with two concentric cuts running to -X.
// Static exterior props are outside both cuts. Evaluate moving B and its
// attachments at each light event (v/c < 1e-8 in the two passes; neglect velocity terms).
function setup(html){
 const start=html.indexOf('<script id="passageFastShader"'),end=html.indexOf('</script>',start);
 let s=html.slice(start,end);
 const sub=(a,b)=>{if(!s.includes(a))throw Error(a);s=s.replaceAll(a,b)};
 sub('vec3 center(int m){return uCenters[m];}',`vec3 center(int m){return uCenters[m];}
 uniform vec3 uRetime;
 float newPass(float u){
  // Symmetric launch and braking in the new experiment. u=5.4 is
  // the meeting, u=10.8 the reflected position. Old retarded images
  // use the previous trajectory until the pairing has been reset.
  
    if(u<=0.)return 0.;
    if(u>=10.8)return 10.76;
    float x=min(u,10.8-u);
    float a=x/.95;
    float f=(x<.95?.95*a*a*a*a*(2.5+a*(-3.+a)):x-.475)*(5.38/(5.4-.475));
    return u<5.4?f:10.76-f;
 }
 float earlierPass(float u){
  if(u<10.35)return max(0.,u)*(5.38/5.4);
  // The previous close-up already samples B beyond twice the observer
  // epoch. Preserve these future events. Between the authored interval
  // and that branch use the unique C2 Hermite connection.
  if(u>=32.)return u*(5.38/5.4);
  if(u>18.){
    float r=(u-18.)/14.;
    return 10.76+(32.*(5.38/5.4)-10.76)*r*r*r*(10.+r*(-15.+6.*r))
         +14.*(5.38/5.4)*r*r*r*(-4.+r*(7.-3.*r));
  }
  if(u>=11.25)return 10.76;
  float h=(11.25-u)/.90;
  return 10.76-(5.38/5.4)*.90*h*h*h*h*(2.5+h*(-3.+h));
 }
 float leftward(float t){
  float u=(uEpochSeconds-uRetime.x+t*uInvC)*uRetime.y;
  if(uRetime.z==0.)return earlierPass(u);
  if(uRetime.z==1.)return newPass(u);
  return mix(earlierPass(u),newPass(u),uRetime.z);
 }
 vec3 eventCenter(int m,float t){
  vec3 pos=center(m);if(m==1)pos.x-=leftward(t);return pos;
 }`);
 sub('X.yzw-center(m)','X.yzw-eventCenter(m,X.x)');
 sub('X.yzw+=center(m)','X.yzw+=eventCenter(m,X.x)');
 sub('q=center(j)+X.yzw','q=eventCenter(j,X.x)+X.yzw');
 sub('q=center(m)+Y.yzw','q=eventCenter(m,Y.x)+Y.yzw');
 // The cut cylinders have different radii and no end caps. At R=2 the
 // outward bank maps to R=1. At small slope it must reach R=2 again on
 // the far side of A. After an A lap the time decreases, so B stays put.
 const loop=s.indexOf('for(int n=0;n<2;n++){\n  if(last==2+3*n');
 const out=s.indexOf('return best;',loop);
 if(loop<0||out<0)throw Error('cut cylinder');
 s=s.slice(0,loop)+s.slice(out);
 sub('z>max(C.y,C.z+P.x+s*D.x)||','');
 
 sub('lastBank=-1;lastPiece=0;',`lastBank=-1;lastPiece=0;
      if(hitMouth==0&&cutPiece==1&&v.x<0.&&leftward(rayTime)==0.&&rayTime*uInvC+uEpochSeconds>=-uClocks[0]*uInvC&&
         dot(q.yz-center(0).yz,v.yz)>0.&&
         length(v.yz)*(center(1).x-center(0).x+uParams.y)<(-v.x)*uParams.x*(1.-uScaleMap[1].x)){
        outColor=vec4(0.,0.,0.,1.);return;
      }`);
 // Shot output only. A residual grazing path without an emitter at the
 // end of the budget contributes no light. Leave the separate singular,
 // unresolved intersection and arithmetic error statuses visible.
 sub('else if(!done){float pat=step(.5,fract((gl_FragCoord.x+gl_FragCoord.y)/9.));col=mix(vec3(.13,.018,.11),vec3(.42,.055,.23),pat);}',
     'else if(!done){col=vec3(0.);}');
 sub('vec4 O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6);',
     'vec4 O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6); if((int(info.w+.5)==5 || (int(info.w+.5)==1 && meta.y>1.5)) && abs(O.y-uCenters[1].x)<.001) O.y-=leftward(rayTime);');
 return (html.slice(0,start)+s+html.slice(end)).replace("if(passLocations['uCut[0]'])bindPassage(passLocations);",`if(passLocations['uCut[0]']){
  bindPassage(passLocations);
  if(settings.retime){
    const loc=passLocations.uRetime||gl.getUniformLocation(passProgram,'uRetime');
    if(!loc)throw Error('no retime');gl.uniform3fv(loc,settings.retime);
  }
 }`).replace('window.portalDebug={getState,setScene,',`window.portalDebug={getState,setScene,orbitCaps(){
   const p=geometry.proper;
   p.cuts=[{sign:-1,r:2,h:.115,grow:false,low:-.09,base:.09},{sign:1,r:1,h:.0575,grow:false,low:-.045,base:.09}];
   p.passage={host:0,guest:1,groups:[{host:0,guest:1}],conflicts:[[0,1]],method:'flat-face-recut',allTimes:true};
   p.coneSegments=bodySegments;p.coneMaterial=elasticState.dataset;
   p.emptyCone=[0,0,0,0,1,0,0];
   p.passageFlags=null;
 },applyShot(o){
   settings.fov=o.fov;settings.retime=o.retime;
   for (let m of geometry.mouths)m.clock=-o.fixed*lightC();
 },`);
}

;(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
try{
 const w=1920,h=1080,ss=2;
 const page=await browser.newPage({viewport:{width:w,height:h}});
 page.on('pageerror',e=>console.error(e.message.slice(0,400)));
 const file=path.resolve('../../portal_realtime_v3_3.html'),url=pathToFileURL(file).href;
 const html=setup(fs.readFileSync(file,'utf8'));

 const modified=html;
 if(!html.includes('uFadePerOctave')||html.includes('mix(spectral,hue'))throw Error('wrong shader');
 await page.route(url,route=>route.fulfill({status:200,body:modified,contentType:'text/html;charset=UTF-8'}));
 await page.goto(url,{timeout:120000});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:120000});
 await page.setViewportSize({width:w*ss,height:h*ss});
const st=await page.evaluate(async cfg=>{
    const d=portalDebug;d.setPaused(true);d.setScene(cfg);d.orbitCaps();d.setSettings({scale:1,clockShift:true});
    await d.prepareRenderer();d.setPaused(true);const gl=d.gl;
    const canvas=document.createElement('canvas'),c=canvas.getContext('2d',{alpha:false});
    window.orbit=(o,w,ss)=>{
     const h=w*9/16;
     if(canvas.width!==w){canvas.width=w;canvas.height=h;c.imageSmoothingQuality='high'}
     let i=0;
     for(const f of (o.samples||[o])){
      d.applyShot(f);d.setCamera(f.camera);d.renderOnce();
      if(gl.getError()||gl.isContextLost())throw Error('GL error');
      if(gl.canvas.width!==w*ss||gl.canvas.height!==h*ss)throw Error('Viewport '+gl.canvas.width+'x'+gl.canvas.height);
      c.globalAlpha=1/(++i);c.drawImage(gl.canvas,0,0,w,h);
     }
     return canvas.toDataURL('image/png').split(',')[1]
    };
    return d.getState().render.renderer;
  },read('../chapter-eight-zoom-chain/next.json'));
 const data=read('take.json');

 const {spawn:launch}=require('node:child_process'),{once:wait}=require('events');
 const dir="D:\\\u4f20\u9001\u95e8\\tmp\\flip-fade-1218\\spectral\\raw\\zero-pair\\take";
 const parts=[[346, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64], ["C:\\Users\\bcy00\\AppData\\Local\\Microsoft\\WinGet\\Packages\\yt-dlp.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\\ffmpeg-N-123778-g3b55818764-win64-gpl\\bin\\ffmpeg.exe", "-v", "error", "-nostdin", "-y", "-xerror", "-threads", "3", "-f", "image2pipe", "-vcodec", "png", "-framerate", "60", "-i", "pipe:0", "-an", "-filter_threads", "2", "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-threads", "6", "-crf", "11", "-g", "60", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", "D:\\\u4f20\u9001\u95e8\\tmp\\flip-fade-1218\\spectral\\346.part.mp4"]], [348, [65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299, 300, 301, 302, 303, 304, 305, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315, 316, 317, 318, 319, 320, 321, 322, 323, 324, 325, 326, 327, 328, 329], ["C:\\Users\\bcy00\\AppData\\Local\\Microsoft\\WinGet\\Packages\\yt-dlp.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\\ffmpeg-N-123778-g3b55818764-win64-gpl\\bin\\ffmpeg.exe", "-v", "error", "-nostdin", "-y", "-xerror", "-threads", "3", "-f", "image2pipe", "-vcodec", "png", "-framerate", "60", "-i", "pipe:0", "-an", "-filter_threads", "2", "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-threads", "6", "-crf", "11", "-g", "60", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", "D:\\\u4f20\u9001\u95e8\\tmp\\flip-fade-1218\\spectral\\348.part.mp4"]], [349, [330, 331, 332, 333, 334, 335, 336, 337, 338, 339, 340, 341, 342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352, 353, 354, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368, 369, 370, 371, 372, 373, 374, 375, 376, 377, 378, 379, 380, 381, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 392, 393, 394, 395, 396, 397, 398, 399, 400, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411, 412, 413, 414, 415, 416, 417, 418, 419, 420, 421, 422, 423, 424, 425, 426, 427, 428, 429, 430, 431, 432, 433, 434, 435, 436, 437, 438, 439, 440, 441, 442, 443, 444, 445, 446, 447, 448, 449, 450, 451, 452, 453, 454, 455, 456, 457, 458, 459, 460, 461, 462, 463, 464, 465, 466, 467, 468, 469, 470, 471, 472, 473, 474, 475, 476, 477, 478, 479, 480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494, 495, 496, 497, 498, 499, 500, 501, 502], ["C:\\Users\\bcy00\\AppData\\Local\\Microsoft\\WinGet\\Packages\\yt-dlp.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\\ffmpeg-N-123778-g3b55818764-win64-gpl\\bin\\ffmpeg.exe", "-v", "error", "-nostdin", "-y", "-xerror", "-threads", "3", "-f", "image2pipe", "-vcodec", "png", "-framerate", "60", "-i", "pipe:0", "-an", "-filter_threads", "2", "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,setsar=1,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-threads", "6", "-crf", "11", "-g", "60", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", "D:\\\u4f20\u9001\u95e8\\tmp\\flip-fade-1218\\spectral\\349.part.mp4"]]];
 const tm=Date.now();
 for(const [id,keys,args] of parts){
    const enc=id?launch(args[0],args.slice(1),{windowsHide:true,stdio:['pipe','ignore','inherit']}):null;
    const exited=enc?wait(enc,'exit'):null;
    try{
      for(const k of keys){
        const buf=Buffer.from(await page.evaluate(([v,w,ss])=>window.orbit(v,w,ss),[data[k],w,ss]),'base64');
        if(enc&&!enc.stdin.write(buf))await wait(enc.stdin,'drain');
        const sample=(k===keys.at(-1)||k===keys[0]||k%100===0);
        if(!id||sample||k===64){
          const file=path.join(dir,(k<0?'-'+String(-k).padStart(3,'0'):String(k).padStart(4,'0'))+'.png');
          fs.writeFileSync(file+'.tmp',buf);fs.renameSync(file+'.tmp',file);
        }
        if(sample)console.log(id,k,keys.at(-1),Math.round((Date.now()-tm)/1000));
      }
      if(enc){enc.stdin.end();if((await exited)[0])throw Error('encoder');fs.renameSync(args.at(-1),args.at(-1).replace('.part.mp4','.mp4'))}
    }finally{enc?.kill()}
 }
 }finally{await browser.close()}})().catch(e=>{console.error(e.stack);process.exitCode=1})