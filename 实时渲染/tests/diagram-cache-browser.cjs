const fs=require('fs'),path=require('path');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{const browser=await chromium.launch({channel:'msedge',headless:true});try{
 const page=await browser.newPage();await page.setContent('<canvas id="a" width="800" height="450"></canvas><canvas id="b" width="800" height="450"></canvas>');
 for(const name of ['core','diagram'])await page.addScriptTag({content:fs.readFileSync(path.join(__dirname,'../studio',name+'.js'),'utf8')});
 const result=await page.evaluate(()=>{
  const a=document.querySelector('#a').getContext('2d',{willReadFrequently:true}),b=document.querySelector('#b').getContext('2d',{willReadFrequently:true});let cases=0;
  for(const direction of [null,[1,0,0],[0,-1,0],[.4,.5,.7],[0,0,0]])for(const surfaceStyle of ['original','focus'])for(const expand of [0,0,.5,1,0])for(const point of [[.8,.3,-.12],[.8,.3,.12],[.8,0,0]]){
   const params={R:2,a:.3,h:.12},actual={left:point,opacity:.65,direction},s=PortalDiagram.state({surfaceStyle},0,actual,params);s.expand=expand;
   // A cached frame must neither accumulate opacity nor retain its old marker.
   PortalDiagram.draw(a,800,450,{...s,marker:[1,-.3,.12]},actual,0);
   a.clearRect(0,0,800,450);PortalDiagram.draw(a,800,450,s,actual,0);
   PortalDiagram.draw(b,800,450,{...s,angles:[13,17,3]},actual,0);
   b.clearRect(0,0,800,450);PortalDiagram.draw(b,800,450,s,actual,0);
   const x=a.getImageData(0,0,800,450).data,y=b.getImageData(0,0,800,450).data;
   for(let i=0;i<x.length;i++)if(x[i]!==y[i])throw Error(`Cache changed pixel ${i}: ${x[i]} != ${y[i]}`);
   cases++;
  }return {cases};
 });console.log(result);console.log('PASS: warm/cold projections match exactly; no accumulated opacity, stale marker or stale focus');
 if(process.argv.includes('--preview')){
  const png=await page.evaluate(()=>{const canvas=document.querySelector('#b');canvas.width=480;canvas.height=300;const ctx=canvas.getContext('2d'),actual={left:[.8,-.3,-.12],opacity:1,direction:[-1,0,0]};ctx.fillStyle='#4c6178';ctx.fillRect(0,0,480,300);const s=PortalDiagram.state({rect:[0,0,1,1]},0,actual,{R:2,a:.3,h:.12});PortalDiagram.draw(ctx,480,300,s,actual,0);return canvas.toDataURL();});
  const output=path.join(require('os').tmpdir(),'portal-diagram-colors.png');fs.writeFileSync(output,Buffer.from(png.split(',')[1],'base64'));console.log(output);
 }
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
