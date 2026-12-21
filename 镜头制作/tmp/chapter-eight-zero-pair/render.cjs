const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
const read=n=>JSON.parse(fs.readFileSync(n,'utf8').replace(/^\uFEFF/,''));
const log=x=>{console.log(x);fs.appendFileSync('render.log',new Date().toISOString()+' '+x+'\n')};
const sleep=t=>new Promise(r=>setTimeout(r,t));
const work=path.resolve('frames');
fs.mkdirSync(work,{recursive:true});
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
async function run(){
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
 try{
  const page=await browser.newPage({viewport:{width:960,height:540}});
  page.on('pageerror',e=>log(e.message.slice(0,400)));
  const file=path.resolve('../../portal_realtime_v3_3.html'),url=pathToFileURL(file).href;
  const html=setup(fs.readFileSync(file,'utf8'));
  await page.route(url,route=>route.fulfill({status:200,body:html,contentType:'text/html;charset=UTF-8'}));
  await page.goto(url,{timeout:120000});
  await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:120000});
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
  log('ready '+st);if(!st.includes('Vulkan'))throw Error('Expected Vulkan');
  let active=Date.now();
  while(Date.now()-active<1100000){
    if(!fs.existsSync('job.json')){await sleep(250);continue;}
    const job=read('job.json');fs.renameSync('job.json',job.id+'.job');if(job.stop)return;
    try{
     const folder=path.join(work,job.id),data=read('take.json'),w=job.w,ss=job.ss||1;
     fs.mkdirSync(folder,{recursive:true});
     await page.setViewportSize({width:w*ss,height:w*ss*9/16}); await sleep(100);
     const t=Date.now();let count=0;
     for(const k of job.frames){
      const png=path.join(folder,String(k).padStart(4,'0')+'.png');
      if(fs.existsSync(png))continue;
      const img=await page.evaluate(([v,w,ss])=>window.orbit(v,w,ss),[data[k],w,ss]);
      fs.writeFileSync(png+'.part',Buffer.from(img,'base64'));fs.renameSync(png+'.part',png);
      ++count;if(count===1||count%40===0)log(job.id+' '+k+' '+(Date.now()-t)+'ms');
      if(fs.existsSync('pause.txt')){fs.renameSync('pause.txt',job.id+'.stopped');break;}
     }
     log(job.id+' end '+(Date.now()-t)+'ms');
    }catch(e){log(job.id+' error '+String(e.stack).slice(0,1300))}
    active=Date.now();
  }
 }finally{await browser.close()}
}
run().catch(e=>{log(String(e.stack).slice(0,1200));process.exitCode=1});
