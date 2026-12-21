const fs=require('fs'),path=require('path'),assert=require('assert');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
  const page=await browser.newPage({viewport:{width:3,height:3}}),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
  let html=fs.readFileSync(path.resolve(__dirname,'../portal_realtime_v3_3.html'),'utf8')
   .replace(/(<script id="inertialFragmentShader"[^>]*>)[\s\S]*?(<\/script>)/,'$1#version 300 es\nprecision highp float;out vec4 outColor;void main(){outColor=vec4(0.);}$2')
   .replace('if(gl.getParameter(gl.STENCIL_BITS)>0){','if(false){');
  await page.goto('about:blank');await page.setContent(html);
  await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:120000,polling:100});
  await page.evaluate(()=>{window.initial=portalDebug.getState();portalDebug.setPaused(true);});
  for(const thin of [false,true])for(const kind of ['steady','general']){
   await page.evaluate(({thin,kind})=>{
    const d=portalDebug,mouths=JSON.parse(JSON.stringify(initial.mouths));
    const keys=kind==='steady'?[{tau:0,omega:[0,.16,0]},{tau:40,omega:[0,.16,0]}]:[{tau:-4},{tau:0,a:[0,.01,0],omega:[0,.1,0]},{tau:4}];
    for(let i=0;i<mouths.length;i++){mouths[i].center=[i*40,0,0];mouths[i].velocity=[0,0,0];}
    for(const i of [2,3])mouths[i].motion={reference:0,mode:kind==='steady'?'loop':'once',keys};
    d.setScene({...initial,params:{R:2,a:thin?0:.3,h:thin?0:.12},mouths,objects:[]});
    d.setSettings({transferEnabled:false,dynamicScale:1,scale:1,rayMix:1,rayMode:1,doppler:false,colorShift:false,debug:0,fov:45});
   },{thin,kind});
   await page.evaluate(()=>portalDebug.prepareRenderer());
   console.log('READY',thin,kind);
   for(const time of kind==='general'?[-8,0,8]:[0])for(const mouth of [2,3])for(const side of [1,-1])for(const material of ['plate','glyph']){
    const result=await page.evaluate(({mouth,side,material,time})=>{
     const d=portalDebug,g=d.geometry,S=g.R,y=g.R+g.a+.35*S;
     const xy=material==='plate'?[.8*.19*S,.85*.25*S]:(mouth%2?[-side*.55*.19*S,.3*.25*S]:[0,-.08*.25*S]);
     const local=[xy[0],y+xy[1],side*(material==='plate'?.012:.05)*S];
     const target=g.worldPoint(mouth,local,time),eye=g.worldEvent(mouth,time,[local[0],local[1],side*1.3*S]),q=eye.q;
     d.setCamera({state:{chart:0,q},coordinateTime:eye.time,properTime:0,mode:'static',forward:target.map((v,i)=>v-q[i]),up:g.mouths[mouth].basis[1]});
     d.renderOnce();const gl=d.gl,p=new Uint8Array(4);gl.readPixels(1,1,1,1,gl.RGBA,gl.UNSIGNED_BYTE,p);
     return {pixel:[...p],error:gl.getError(),size:[gl.drawingBufferWidth,gl.drawingBufferHeight]};
    },{mouth,side,material,time});
    console.log({thin,kind,time,mouth,side,material,...result});assert.equal(result.error,0);assert.deepEqual(result.size,[3,3]);
    const [r,g,b]=result.pixel;
    assert(material==='plate'?g>r*1.1&&g>b*1.1:side>0?r>b*1.8:b>r*1.8,'Wrong material '+JSON.stringify({thin,kind,mouth,side,material,result}));
   }
  }
  assert.deepEqual(errors,[]);console.log('PASS: dynamic A/B plates retain pair color on both faces; only letters use orange/blue (finite/thin, steady/general).');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
