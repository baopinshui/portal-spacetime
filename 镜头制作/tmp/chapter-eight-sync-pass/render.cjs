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
 // T=0 is the joint crossing. The event time is local to this origin.
 float leftward(float t){
    float u=5.4+(uEpochSeconds+t*uInvC)*(5.4/2.1);
    if(u<=0.)return 0.;
    if(u>=10.8)return 10.76;
    float x=min(u,10.8-u);
    float a=x/.95;
    float f=(x<.95?.95*a*a*a*a*(2.5+a*(-3.+a)):x-.475)*(5.38/(5.4-.475));
    return u<5.4?f:10.76-f;
 }
 vec3 eventCenter(int m,float t){
  vec3 pos=center(m);if(m==1)pos.x-=leftward(t);return pos;
 }`);
 sub('X.yzw-center(m)','X.yzw-eventCenter(m,X.x)');
 sub('X.yzw+=center(m)','X.yzw+=eventCenter(m,X.x)');
 sub('q=center(j)+X.yzw','q=eventCenter(j,X.x)+X.yzw');
 sub('q=center(m)+Y.yzw','q=eventCenter(m,Y.x)+Y.yzw');
 // The cut cylinders have different radii and no end caps. At R=2 the
 // outward bank maps to R=1 at half the local time, and vice versa.
 const loop=s.indexOf('for(int n=0;n<2;n++){\n  if(last==2+3*n');
 const out=s.indexOf('return best;',loop);
 if(loop<0||out<0)throw Error('cut cylinder');
 s=s.slice(0,loop)+s.slice(out);
 sub('z>max(C.y,C.z+P.x+s*D.x)||','');
 
 // The observer moves in the same flat covering coordinates as B.
 // On crossing the cylindrical chart seam transform the whole light state.
 sub('bool traceStopped=false;',`bool traceStopped=false;
    float eyeR=length(q.yz-center(0).yz);
    if(q.x<center(0).x-.09&&eyeR>2.){
      crossCut(0,1,q,v,rayTime,rayDT,rayScale);lastBank=-1;
    }else if(q.x<eventCenter(1,rayTime).x-.045&&eyeR<1.){
      crossCut(1,1,q,v,rayTime,rayDT,rayScale);lastBank=-1;
    }`);
 // At an outward wall of A, D is the axial distance left of the rim.
 // Each succeeding ray segment crosses from radius 1 to 2. Its transverse
 // length lies in [1,sqrt(3)] and transverse impact halves each lap.
 // D_next >= D/2 + slope - max(B-A). Bound B's excursion including
 // accumulated flight time and verify that no marker is reachable.
 sub('lastBank=-1;lastPiece=0;',`lastBank=-1;lastPiece=0;
      if(hitMouth==0&&cutPiece==1&&v.x<0.&&dot(q.yz-center(0).yz,v.yz)>0.){
        vec2 r=q.yz-center(0).yz;
        float h=length(v.yz),d=center(0).x-q.x;
        float earlier=max(0.,-.5*(uEpochSeconds+rayTime*uInvC));
        float adv=min(5.38*h,2.81*(earlier*h+1.733*uInvC));
        float gap=-v.x-adv,behind=min(.5*d*h,gap);
        bool sphereClear=behind-.17*v.x>.09501*h||
            1.265*abs(v.y)>.09501*h+.5*abs(r.x*v.z-r.y*v.y);
        if(gap>.04501*h&&sphereClear&&behind-.145*v.x>.05001*h){
          outColor=vec4(0.,0.,0.,1.);return;
        }
      }`);
 // Shot output only. A residual grazing path without an emitter at the
 // end of the budget contributes no light. Leave the separate singular,
 // unresolved intersection and arithmetic error statuses visible.
 sub('else if(!done){float pat=step(.5,fract((gl_FragCoord.x+gl_FragCoord.y)/9.));col=mix(vec3(.13,.018,.11),vec3(.42,.055,.23),pat);}',
     'else if(!done){col=vec3(0.);}');
 sub('vec4 O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6);',
     'vec4 O=obj(row,0),U=obj(row,1),sz=obj(row,5),info=obj(row,6); if((int(info.w+.5)==5 || (int(info.w+.5)==1 && meta.y>1.5)) && abs(O.y-uCenters[1].x)<.001) O.y-=leftward(rayTime);');
 return (html.slice(0,start)+s+html.slice(end)).replace('window.portalDebug={getState,setScene,',`window.portalDebug={getState,setScene,orbitCaps(){
   const p=geometry.proper;
   p.cuts=[{sign:-1,r:2,h:.115,grow:false,low:-.09,base:.09},{sign:1,r:1,h:.0575,grow:false,low:-.045,base:.09}];
   p.passage={host:0,guest:1,groups:[{host:0,guest:1}],conflicts:[[0,1]],method:'flat-face-recut',allTimes:true};
   p.coneSegments=bodySegments;p.coneMaterial=elasticState.dataset;
   p.emptyCone=[0,0,0,0,1,0,0];
   p.passageFlags=null;
 },applyShot(o){
   settings.fov=o.fov;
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
  },read('base.json'));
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
