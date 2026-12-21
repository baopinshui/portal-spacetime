const {chromium}=require('playwright'),fs=require('fs'),{fileURLToPath}=require('url');
const data=JSON.parse(fs.readFileSync('tmp/comparison_1218/plan.json','utf8'));
const {rows,pages}=data;
const head=`<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0}body{background:#17191c;color:#f5f5f5;font:34px "Microsoft YaHei",sans-serif}
header{height:98px;display:flex;align-items:center;gap:28px;padding:0 30px}
header b{font-size:42px;font-weight:600}header em{font:700 39px Consolas;color:#b0b5c2}
header span{margin-left:auto;color:#dfd4c1;font-size:32px}
section{display:flex;align-items:stretch;gap:32px;margin:0 28px}
main{min-width:0;flex:1}aside{display:flex;gap:9px}
figure{flex:1;min-width:0}
figure img{display:block;width:100%;object-fit:contain;background:#08090a}
figcaption{height:78px;display:flex;align-items:center;gap:20px;font:600 36px Consolas;color:#e4e8ec}
figcaption strong{font:600 29px "Microsoft YaHei";color:#ffca75}
main+main strong{color:#78dbd2}
</style>`
function group(r){
 const counts=[r.ids.length,r.t.length],sum=counts.reduce((a,b)=>a+b)
 const heights=[0,0,800,612,500,435,385],h=heights[sum]
 const sides=[r.sketch,r.frames].map((src,i)=>{
 const weight=counts[i]**0.79*(i?1.09:1)
 return '<main style="flex:'+weight+'"><aside>'+src.map((u,k)=>'<figure><img style="height:'+h+'px" src="'+u+'"><figcaption><strong>'+(i?'成片':'草图')+'</strong>'+(i?r.tc[k]:('00'+r.ids[k]).slice(-3))+'</figcaption></figure>').join('')+'</aside></main>'}).join('')
 return [head+'<header><em>'+r.num+'</em><b>'+r.title+'</b><span>'+r.note+'</span></header><section>'+sides+'</section>',2880,h+176]
}
async function make(p,doc,width,height,file){
 await p.setViewportSize({width,height});await p.setContent(doc);
 await p.evaluate(async()=>{await Promise.all([...document.images].map(im=>im.decode()));await document.fonts.ready})
 const size=await p.evaluate(()=>[document.body.scrollWidth,document.body.scrollHeight])
 if(size[0]>width||size[1]>height)throw Error('overflow '+size+' '+file)
 await p.screenshot({path:fileURLToPath(file),timeout:60000})
}
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true,chromiumSandbox:true})
 try{
 const p=await browser.newPage()
 fs.writeFileSync('tmp/comparison_1218/base.html','<!doctype html>');await p.goto(require('url').pathToFileURL(require('path').resolve('tmp/comparison_1218/base.html')).href)
 const subset=process.argv.slice(2).map(Number)
 for(let i=0;i<rows.length;i++){
 const r=rows[i];if(subset.length&&!subset.includes(i+1)) continue
 if(!subset.length&&fs.existsSync(fileURLToPath(r.uri)))continue
 await make(p,...group(r),r.uri)
 if(i%10===0)console.log(r.num)
 }
 
 for(const part of pages.filter(z=>subset.some(i=>i>z.l&&i<=z.h))){
 const groupRows=rows.slice(part.l,part.h)
 const html='<!doctype html><style>*{margin:0;box-sizing:border-box}body{background:#41444a;display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:10px}img{width:100%;display:block;align-self:center}div{align-content:center;background:#17191c}div:last-child:nth-child(odd){grid-column:span 2}div:last-child:nth-child(odd) img{width:65%;margin:auto}</style>'+groupRows.map(r=>'<div><img src="'+r.uri+'"></div>').join('')
 await p.setViewportSize({width:4800,height:100})
 await p.setContent(html);await p.evaluate(async()=>Promise.all([...document.images].map(im=>im.decode())))
 const h=await p.evaluate(()=>Math.ceil(document.body.getBoundingClientRect().height))
 await p.setViewportSize({width:4800,height:h});await p.screenshot({path:fileURLToPath(part.uri),timeout:60000})
 console.log(part.file,h)
 }
 }finally{await browser.close()}
})()
