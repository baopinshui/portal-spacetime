const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
const read=n=>JSON.parse(fs.readFileSync(n,'utf8').replace(/^\uFEFF/,''));
const log=x=>{console.log(x);fs.appendFileSync('render.log',new Date().toISOString()+' '+x+'\n')};
const sleep=t=>new Promise(r=>setTimeout(r,t));
const work=path.resolve('frames');
fs.mkdirSync(work,{recursive:true});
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
async function run(){
 const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
 try{
  const page=await browser.newPage({viewport:{width:960,height:540}});
  page.on('pageerror',e=>log(e.message.slice(0,900)));page.on('console',msg=>{if(msg.type()==='error')log(msg.text().slice(0,900))});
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
     const folder=path.join(work,job.id),data=read(job.id+'.json'),w=job.w,ss=job.ss||1;
     fs.mkdirSync(folder,{recursive:true});
     await page.setViewportSize({width:w*ss,height:w*ss*9/16}); await sleep(100);
     const t=Date.now();let count=0;
     for(const k of job.frames){
      const png=path.join(folder,(k<0?'-'+String(-k).padStart(3,'0'):String(k).padStart(4,'0'))+'.png');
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
