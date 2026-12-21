const path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:129,height:129}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await page.goto(pathToFileURL(path.join(__dirname,'../portal_realtime_v3_3.html')).href,{waitUntil:'commit'});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:120000,polling:100});
 console.log(await page.evaluate(()=>{
  const d=portalDebug,check=(v,m)=>{if(!v)throw Error(m)},near=(a,b)=>check(Math.abs(a-b)<1e-7,`${a} != ${b}`);check(d.getState().render.ready,JSON.stringify(d.getState().render));d.setPaused(true);
  const legacy=d.getState();legacy.mouths[2].gluing={twist:37,handedness:'flip'};d.setScene(legacy);check(!document.querySelector('#editTwist'),'Removed twist control still exists');
  const select=document.querySelector('#objectSelect');select.value='mouth3';select.dispatchEvent(new Event('change'));document.querySelector('#gluePreserve').click();document.querySelector('#applyObject').click();
  const saved=d.getState();check(saved.mouths[2].gluing.handedness==='preserve',document.querySelector('#editorMessage').textContent);near(saved.mouths[2].gluing.twist,0);near(saved.mouths[0].gluing.twist,0);
  select.value='mouth2';select.dispatchEvent(new Event('change'));check(document.querySelector('#gluePreserve').getAttribute('aria-pressed')==='true','A/B must share controls');near(d.getState().mouths[2].gluing.twist,0);
  d.setScene(saved);select.value='mouth3';select.dispatchEvent(new Event('change'));near(d.getState().mouths[2].gluing.twist,0);
  select.value='mouth1';select.dispatchEvent(new Event('change'));document.querySelector('#motionRoll').click();document.querySelector('#applyObject').click();
  check(d.proper.active,document.querySelector('#editorMessage').textContent);const tr=d.proper.tracks[1],ref=tr.m.motion.reference,frame=tr.at(ref).F;
  check(tr.loop&&tr.spinAxis[2]===1,'Roll must use the optimized continuous normal-axis track');
  for(const cycles of [-3,0,4]){const state=tr.at(ref+(cycles+.25)*tr.period);frame[2].forEach((v,j)=>near(state.F[1][j],v));frame[3].forEach((v,j)=>near(state.F[3][j],v));}
  const rolling=d.getState();d.setScene(rolling);check(d.proper.tracks[1].loop&&d.geometry.mouths[1].motion.keys[0].omega[2]>0,'Roll did not survive scene reload');d.setScene(saved);
  const image=()=>{d.renderOnce();const gl=d.gl,p=new Uint8Array(129*129*4);gl.readPixels(0,0,129,129,gl.RGBA,gl.UNSIGNED_BYTE,p);check(!gl.getError(),'GL error');return p;};
  const center=p=>Array.from(p.slice((64*129+64)*4,(64*129+64)*4+3)),I=[[1,0,0],[0,1,0],[0,0,1]],J=[[-1,0,0],[0,1,0],[0,0,-1]];
  const colors=[];
  for(const handedness of ['flip','preserve'])for(const roll of [0,37,90,-75]){
    const a=roll*Math.PI/180,e=handedness==='preserve'?1:-1,x=.4,y=.15,position=[Math.cos(a)*e*x-Math.sin(a)*y,Math.sin(a)*e*x+Math.cos(a)*y,-1.5];
    const B=[[Math.cos(a),Math.sin(a),0],[-Math.sin(a),Math.cos(a),0],[0,0,1]];
    const mouths=[{center:[100,0,0],basis:I},{center:[200,0,0],basis:I},{center:[0,0,3.6],basis:J,gluing:{twist:123,handedness}},{center:[0,0,-3.6],basis:B}].map(m=>({...m,velocity:[0,0,0],clock:0}));
    d.setScene({params:{R:2,a:.3,h:.12},mouths,objects:[{id:'target',type:'sphere',chart:0,position,velocity:[0,0,0],size:[.15,.15,.15],color:[1,.02,.01],angles:[0,0,0],time:0,proper:0}],camera:{state:{chart:0,q:[x,y,0]},mode:'static',forward:[0,0,1],up:[0,1,0],coordinateTime:0,properTime:0},settings:{rayMode:1,fov:45}});
    const p=center(image());check(p[0]>100&&p[0]>p[2]*2,'Shader did not hit the correctly glued target '+JSON.stringify({roll,handedness,p}));colors.push(p);
  }
  // Verify accumulated material orientation against CPU-transformed tetrads.
  d.setScene(saved);const seg=d.segments.find(s=>s.period),period=seg.period,cycle=17,time=(cycle+.1)*period;
  d.setCamera({state:{chart:0,q:[3,0,.8*.1*period]},mode:'static',forward:[-1,0,0],up:[0,1,0],coordinateTime:time,properTime:0});d.setSettings({rayMode:1,fov:45});const actual=image(),gl=d.gl;
  d.segments.forEach((s,row)=>{if(!s.period)return;const E=PortalGluing.repeatFrame(s.E,s.periodRotation,cycle);for(let j=0;j<3;j++)gl.texSubImage2D(gl.TEXTURE_2D,0,2+j,row,1,1,gl.RGBA,gl.FLOAT,new Float32Array(E[j]));gl.texSubImage2D(gl.TEXTURE_2D,0,15,row,1,1,gl.RGBA,gl.FLOAT,new Float32Array([0,0,1,0]));});
  const expected=image();let different=0;for(let i=0;i<actual.length;i++)if(Math.abs(actual[i]-expected[i])>3)different++;check(different<50,'GPU periodic orientation differs from CPU tetrad: '+different);
  // Scene/timeline imports must erase legacy twist, including nested patches.
  const scene=JSON.parse(JSON.stringify(saved)),endMouths=JSON.parse(JSON.stringify(scene.mouths));endMouths[2].gluing.twist=97;
  scene.mouths[2].gluing.twist=37;
  const exported=portalStudio.load({scene,timeline:{fps:60,width:129,height:129,shots:[{duration:1,kind:'transition',scene:{mouths:scene.mouths},sceneKeys:[{t:0,mouths:scene.mouths},{t:1,mouths:endMouths}]}]}});portalStudio.seek(.5);near(d.getState().mouths[2].gluing.twist,0);check(d.getState().mouths[2].gluing.handedness==='preserve','Timeline lost parity');
  const shot=exported.timeline.shots[0];for(const state of [exported.scene,shot.scene,...shot.sceneKeys])near(state.mouths[2].gluing.twist,0);portalStudio.clear();
  d.setScene(saved);return {colors,periodicImageDifferences:different,gluing:d.getState().mouths[2].gluing};
 }));assert.deepStrictEqual(errors,[]);console.log('PASS: forced-zero twist, roll shortcut/cycles/reload, parity controls, shader rays, cumulative orientation and timeline import/export');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
