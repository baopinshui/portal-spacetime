from batch import *
work=stage/'raw'
def dr(n):return w.parent/('chapter-eight-'+n)
def size(j):return rows[j][2]-rows[j][1]
def group(n,clips=None,keys=None,source='take'):
 print('RENDER',n,source,time.ctime(),flush=True)
 out=work/n/source;out.mkdir(exist_ok=True,parents=True)
 blocks=[]
 if clips:
    k=899 if n=='clock-normal' else 0
    for j in clips:
        if not done(j):blocks.append([j,list(range(k,k+size(j))),encoder(stage/f'{j}.part.mp4')])
        k+=size(j)
 else:
    todo=[k for k in keys if not (out/('%04d.png'%k)).exists()]
    if todo:blocks.append([0,todo,None])
 if not blocks:return
 space()

 d=w.parent/('chapter-eight-'+n)
 plain=(d/'pull.js').is_file()
 doc=(d/'render.cjs').read_text('utf8')
 js=doc[:doc.index('async function run()')] if not plain else (d.parent/'chapter-eight-clock-test/start.cjs').read_text('utf8').split('async function start(')[0]
 js=js.replace("fs.mkdirSync(work,{recursive:true});","").replace("fs.appendFileSync('render.log',new Date().toISOString()+' '+x+'\\n')","")
 js+=r"""
;(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
try{
 const w=1920,h=1080,ss=2;
 const page=await browser.newPage({viewport:{width:w,height:h}});
 page.on('pageerror',e=>console.error(e.message.slice(0,400)));
 const file=path.resolve('../../portal_realtime_v3_3.html'),url=pathToFileURL(file).href;
 """
 if plain:
    js+="const read=name=>JSON.parse(fs.readFileSync(name,'utf8').replace(/^\\uFEFF/,''));\n"
    q=(d.parent/'chapter-eight-clock-test/start.cjs').read_text('utf8')
    js+=q[q.index('const source='):q.index('await page.route')].replace('const source=', 'const html=')
 else:js+="const html=setup(fs.readFileSync(file,'utf8'));\n"
 js+=r"""
 const modified=html;
 if(!html.includes('uFadePerOctave')||html.includes('mix(spectral,hue'))throw Error('wrong shader');
 await page.route(url,route=>route.fulfill({status:200,body:modified,contentType:'text/html;charset=UTF-8'}));
 await page.goto(url,{timeout:120000});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:120000});
 """
 js+="await page.setViewportSize({width:w*ss,height:h*ss});\n"
 if plain:
    js+=doc[doc.index('const cfg='):doc.index("fs.writeFileSync('stock.json'")]
    js+=f"const job={{id:'{source}'}},data=read('{source}.json');\n"
    js+=next(line for line in doc.splitlines() if 'pull.js' in line)+'\n'
 else:
    js+=doc[doc.index('const st=await page.evaluate'):doc.index("));",doc.index('},read('))+3]
    js+="\n const data=read('"+source+".json');\n"

 js+=r"""
 const {spawn:launch}=require('node:child_process'),{once:wait}=require('events');
 const dir="""+json.dumps(str(out))+""";
 const parts="""+json.dumps(blocks)+""";
 const tm=Date.now();
 for(const [id,keys,args] of parts){
    const enc=id?launch(args[0],args.slice(1),{windowsHide:true,stdio:['pipe','ignore','inherit']}):null;
    const exited=enc?wait(enc,'exit'):null;
    try{
      for(const k of keys){
        const buf=Buffer.from("""+("(await page.evaluate(o=>window.stage(o),data.frames[k])).png" if plain else "await page.evaluate(([v,w,ss])=>window.orbit(v,w,ss),[data[k],w,ss])")+r""",'base64');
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
 }finally{await browser.close()}})().catch(e=>{console.error(e.stack);process.exitCode=1})"""
 f=out/'go.cjs'
 f.write_text(js,'utf8')
 sp.run(['node',str(f)],cwd=d,check=True,timeout=3600)
 if clips:assert all(done(j) for j in clips)
 print('FINISHED',n,source,time.ctime(),flush=True)
jobs=[('clock-edges',[325,326,327]),('clock-normal',[328]),('backout',[332]),('future',[333,334,335,336]),('zoom-chain',[341]),('pocket-orbit',[342,343,344,345]),('zero-pair',[346,348,349]),('sync-pass',None,range(252)),('wave-follow',None,range(-642,1085),'master'),('ray-chain',None,[112,*range(142,608)],'final'),('weyl-recall',None,range(256),'background'),('shrinking-gate',None,range(11,279),'master'),('shrinking-gate',None,range(279,317),'brake'),('shrinking-gate',None,[230],'clear')]
if __name__=='__main__':
 for job in jobs:
    if len(sys.argv)>1 and job[0] not in sys.argv:continue
    try:group(*job)
    except Exception:traceback.print_exc()
