const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
const read=n=>JSON.parse(fs.readFileSync(n,'utf8').replace(/^\uFEFF/,''));
const log=x=>{console.log(x);};
const sleep=t=>new Promise(r=>setTimeout(r,t));
const work=path.resolve('frames');

// Reuse the released renderer's exact disk/rim and exterior shader.
function setup(html){
 const start=html.indexOf('<script id="passageFastShader"'),end=html.indexOf('</script>',start);
 let s=html.slice(start,end);
 const sub=(a,b)=>{if(!s.includes(a))throw Error(a);s=s.replaceAll(a,b)};
 sub('    vec4 O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6);',
     '    if(row>=uObjectCount-3){nextRow=following;continue;}vec4 O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6);');
 s=s.slice(0,s.indexOf('// A cut is one bank'))+fs.readFileSync('train.glsl','utf8')+'\n'+s.slice(s.indexOf('void main(){'));
 sub('lastBank=uCutContact.x;lastPiece=uCutContact.y;', '');
 const lo=s.indexOf('    if((chart==1||chart==2)&&uCut[');
 s=s.slice(0,lo)+s.slice(s.indexOf('      int pgStepCount',lo));
 sub('lastBank=2*rayPair+(q.x>0.?1:0);lastPiece=4;','');
 sub('if(uCut[2*rayPair].x!=0.)flatExit(chart,q,v,rayTime,rayDT,rayScale);','');
 // Exit from the normalized throat by an exact similarity.
 sub('void throatToExternal4','bool insidePocket=false,lastA=false,lastB=false;vec4 entered;float outsideT=0.;void throatToExternal4');
 const ext=s.indexOf('void throatToExternal4');
 const stop=s.indexOf('chart=0;',ext);
 s=s.slice(0,stop)+`
   insidePocket=m==1&&entered.w>0.;
   lastB=m==1;lastA=m==0;outsideT=entered.z;
   if(m==1){
    q=vec3(entered.x,center(0).yz)+(q-center(1))*entered.y;
    rayScale/=entered.y;
   }
   `+s.slice(stop);
 sub('  bool traceStopped=false;',`
   bool traceStopped=false;
   outsideT=uShot.x;
   entered=host(uShot.x);
   vec3 delta=q-center(0);
   insidePocket=delta.x<0.;
   if(abs(delta.x)<uParams.y&&length(delta.yz)<uParams.x){
      // Observer in the positive bank of A, extended smoothly to B1.
      q=transpose(basis(0))*delta;v=transpose(basis(0))*v;
      q.z=-q.z;v.z=-v.z;chart=1;
   }
 `);
 const i=s.indexOf('    shadeK=frame;float ts='),j=s.indexOf('      if(chart==3)p=v*rimScale(q);events++;',i);
 s=s.slice(0,i)+`
    shadeK=frame;float ts=FAR;
    if(chart==0){
      mouthUnresolvedDistance=FAR;
      vec4 o=vec4(0.);
      bool marker=false,enterA=false;
      float hit=FAR;
      if(insidePocket){
        train(q,v,rayTime,hit,o,marker);
        if(hit>=FAR*.5){outColor=vec4(0.,0.,0.,1.);return;}
      }else{
        ts=scene4(chart,q,v,rayTime,rayDT);hit=ts;
        if(outsideT<0.)testB(priorB(outsideT),q,v,rayTime,!lastB,hit,o,marker);
        if(!lastA){
          mouthDim=uParams;
          float da=mouthHitLocal(transpose(basis(0))*(q-center(0)),transpose(basis(0))*v,hit);
          if(da<hit){
             hit=da;enterA=true;marker=false;
             o=outsideT==uShot.x?host(outsideT):entered;
          }
        }
        if(hit>=ts){
          shadeDistance=ts;shadeLength=lengthRay;
          if(ts>=FAR*.5){col=sky(v);sourceEnergy=-rayDT*rayScale;}
          done=true;break;
        }
      }
      if(marker){shadeDistance=hit/o.y;shadeLength=lengthRay/o.y;done=true;break;}
      q+=v*hit;lengthRay+=hit;
      entered=o;
      if(enterA){
        rayTime-=hit;
        externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,0,false);
      }else{
        q=center(1)+(q-origin(o))/o.y;
        rayScale*=o.y;rayTime=0.;
        externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,1,false);
        rayTime=(o.z-uShot.x)/uInvC-hit*2./o.y;
      }
`+s.slice(j);
 sub('else if(!done){float pat=step(.5,fract((gl_FragCoord.x+gl_FragCoord.y)/9.));col=mix(vec3(.13,.018,.11),vec3(.42,.055,.23),pat);}','else if(!done){col=vec3(0.);}');
 return (html.slice(0,start)+s+html.slice(end))
 .replace("function unitsUniforms(){","let waveRows=new Float32Array(4);function unitsUniforms(){uniform('uShot','uniform4fv',waveRows);")
 .replace('window.portalDebug={getState,setScene,',`window.portalDebug={getState,setScene,orbitCaps(){
   const p=geometry.proper;
   p.cuts=[{sign:-1,r:2,h:.115,grow:false,low:-.09,base:.09},{sign:1,r:1,h:.0575,grow:false,low:-.045,base:.09}];
   p.passage={host:0,guest:1,groups:[{host:0,guest:1}],conflicts:[[0,1]],method:'flat-face-recut',allTimes:true};
   p.coneSegments=bodySegments;p.coneMaterial=elasticState.dataset;
   p.emptyCone=[0,0,0,0,1,0,0];
   p.passageFlags=null;
 },applyShot(o){
   settings.fov=o.fov;waveRows.set(o.motion);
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
  },read('base.json'));
 const data=read('final.json');

 const {spawn:launch}=require('node:child_process'),{once:wait}=require('events');
 const dir="D:\\\u4f20\u9001\u95e8\\tmp\\flip-fade-1218\\spectral\\raw\\ray-chain\\final";
 const parts=[[0, [112, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299, 300, 301, 302, 303, 304, 305, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315, 316, 317, 318, 319, 320, 321, 322, 323, 324, 325, 326, 327, 328, 329, 330, 331, 332, 333, 334, 335, 336, 337, 338, 339, 340, 341, 342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352, 353, 354, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368, 369, 370, 371, 372, 373, 374, 375, 376, 377, 378, 379, 380, 381, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 392, 393, 394, 395, 396, 397, 398, 399, 400, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411, 412, 413, 414, 415, 416, 417, 418, 419, 420, 421, 422, 423, 424, 425, 426, 427, 428, 429, 430, 431, 432, 433, 434, 435, 436, 437, 438, 439, 440, 441, 442, 443, 444, 445, 446, 447, 448, 449, 450, 451, 452, 453, 454, 455, 456, 457, 458, 459, 460, 461, 462, 463, 464, 465, 466, 467, 468, 469, 470, 471, 472, 473, 474, 475, 476, 477, 478, 479, 480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505, 506, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 517, 518, 519, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 543, 544, 545, 546, 547, 548, 549, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607], null]];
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