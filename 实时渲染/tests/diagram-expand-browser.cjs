const fs=require('fs'),path=require('path'),assert=require('assert');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true});try{
 const page=await browser.newPage({viewport:{width:800,height:450}});
 await page.setContent('<canvas width="800" height="450"></canvas>');
 for(const name of ['core','diagram'])await page.addScriptTag({content:fs.readFileSync(path.join(__dirname,'../studio',name+'.js'),'utf8')});
 const rows=await page.evaluate(()=>{
  const c=document.querySelector('canvas'),ctx=c.getContext('2d'),params={R:2,a:.8,h:.55},actual={left:[1.3,.8,-.55]};
  function frame(expand){ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height);
   const s=PortalDiagram.state(null,0,actual,params);s.expand=expand;
   const {rect}=PortalDiagram.draw(ctx,c.width,c.height,s,actual,0);
   const pixel=(x,y)=>ctx.getImageData(Math.floor(x),Math.floor(y),1,1).data[0];
   return {expand,rect,outer:pixel(2,2),inner:pixel(rect.x+5,rect.y+5),future:pixel(740,400)};
  }
  return [0,.0001,.25,.5,.75,1,.75,.5,.25,.0001,0].map(frame);
 });
 for(const r of rows){
  assert(Math.abs(r.outer-255*(1-.74*r.expand))<=2,'Backdrop must dim uniformly with expansion');
  assert(Math.abs(r.inner-255*(1-.74*r.expand)*(1-(.34+.6*r.expand)))<=3,'Panel backing must follow current bounds');
  if(r.expand<.75)assert.equal(r.future,r.outer,'Final panel area must not darken before panel reaches it');
 }
 for(let i=0;i<5;i++)assert.deepStrictEqual(rows[i],rows[10-i],'Collapse must retrace expansion');
 assert(Math.abs(rows[0].inner-rows[1].inner)<=1,'No black flash on entry');
 console.log('PASS: progressive uniform dimming, moving dark rectangle, continuous endpoints and reversible collapse');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
