const fs=require('fs'),path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true,args:['--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:320,height:180}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
 await page.addInitScript(()=>{const raf=requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(t=>{if(!window.portalDebug?.getState().render.ready&&!window.portalDebug?.getState().render.stopped)cb(t);});});
 await page.goto(pathToFileURL(path.join(__dirname,'../portal_realtime_v3_3.html')).href,{waitUntil:'commit'});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready||window.portalDebug?.getState().render.stopped,null,{timeout:120000});
 console.log(await page.evaluate(()=>{
  const d=portalDebug,check=(x,m)=>{if(!x)throw Error(m)},initial=d.getState();check(initial.render.ready,JSON.stringify(initial.render));d.setPaused(true);
  check(initial.mouths.length===4,'Default must have two pairs');const obj=initial.objects.find(o=>o.id==='loopClock');check(obj.loopPair===1&&obj.velocity[2]===.8,'Default loop clock');
  const repeat=d.segments.find(s=>s.id==='loopClock'),period=repeat.period;
  document.querySelector('#addPortalPair').click();check(d.getState().mouths.length===6,document.querySelector('#editorMessage').textContent);check(document.querySelector('#objectSelect').value==='mouth4','New pair editable');
  const saved=d.getState();d.setScene(saved);check(d.getState().mouths.length===6,'Pair persistence');
  d.setScene(initial);
  const I=[[1,0,0],[0,1,0],[0,0,1]];
  const sample=(time,chart=0,pair=0,q=[3,0,0],forward=[-1,0,0])=>{d.setCamera({state:{chart,pair,q},coordinateTime:time,properTime:0,mode:'static',forward,up:[0,1,0]});d.setSettings({rayMode:1,fov:65});d.renderOnce();const p=new Uint8Array(4),gl=d.gl;gl.readPixels(160,90,1,1,gl.RGBA,gl.UNSIGNED_BYTE,p);check(!gl.getError(),'GL error');const area=new Uint8Array(48*48*4);gl.readPixels(136,66,48,48,gl.RGBA,gl.UNSIGNED_BYTE,area);let gold=0;for(let i=0;i<area.length;i+=4)if(area[i]>area[i+2]+20)gold++;return {center:Array.from(p),gold};};
  // The body remains present at the same periodic phase, even far in the past/future.
  const colors=[sample(0),sample(period),sample(1000*period),sample(-1000*period)];for(const p of colors)check(p.gold>30,'Periodic clock vanished: '+JSON.stringify(p));
  // Stand inside the second throat; this must render its actual material patches.
  const entry=(3.6-.3)/.8,inside=entry+Math.PI*.12/(2*.8);sample(inside,1,1,[1,0,0],[-1,0,0]);
  const capColors=[];
  for(let mouth=0;mouth<4;mouth++){
    const g=d.geometry,marker=[g.R+g.a+.22*g.R,0,0],target=g.worldPoint(mouth,marker,0),row=[];
    for(const dir of [[0,0,1],[0,0,-1],[1,0,0]]){
      const q=g.worldPoint(mouth,marker.map((v,i)=>v+.8*dir[i]),0),forward=target.map((v,i)=>v-q[i]);
      row.push(sample(0,0,0,q,forward).center);
    }
    check(row[0][0]>row[0][2]*1.8,'Front cap must be orange');check(row[1][2]>row[1][0]*1.8,'Rear cap must be blue');capColors.push(row);
  }
  check(capColors[0][2][0]>capColors[0][2][1],'First pair red band');check(capColors[1][2][0]>capColors[1][2][1],'Matching first-pair band');
  check(capColors[2][2][1]>capColors[2][2][0],'Second pair green band');check(capColors[3][2][1]>capColors[3][2][0],'Matching second-pair band');
  const doc={scene:saved,timeline:{fps:60,width:320,height:180,shots:[{duration:2,timeScale:1}]}};portalStudio.load(doc);portalStudio.seek(1);check(d.getState().mouths.length===6,'Timeline pair count');portalStudio.clear();
  d.setScene(initial);d.setCamera({state:{chart:0,q:[9,7,12]},coordinateTime:0,mode:'static',forward:[-9,-7,-12],up:[0,1,0]});d.renderOnce();portalStudio.live();
  return {capColors,period,segments:d.segments.filter(s=>s.id==='loopClock').length,colors};
 }));
 await page.setViewportSize({width:960,height:600});await page.evaluate(()=>{portalDebug.renderOnce();portalStudio.live();});
 await page.screenshot({path:path.join(process.env.TEMP,'portal-multi-pair.png')});
 assert.deepStrictEqual(errors,[]);console.log('PASS: default loop, rendered periodic clock, second throat, add/edit/list/JSON/timeline, shader validation');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
