from impact import *
import re
result=w/'ab'
result.mkdir(exist_ok=True)
# Short single-frame tests only. Never publish the in-memory shader or access any job queue.
sizes={'clock-edges':[0,220,475,731],'clock-normal':[948,1180,1380,1650,1950],'backout':[25,84,177],'shrinking-gate':[33,143,262],'future':[160,619,818,1258,1408],'zoom-chain':[216],'pocket-orbit':[250,501,711,992],'zero-pair':[64,144,450],'wave-follow':[-332,-36,1,205,474,657,945],'ray-chain':[304,421]}
def probe(n,keys):
 d=w.parent/('chapter-eight-'+n)
 plain=(d/'pull.js').is_file()
 doc=(d/'render.cjs').read_text('utf8')
 js=doc[:doc.index('async function run()')] if not plain else (d.parent/'chapter-eight-clock-test/start.cjs').read_text('utf8').split('async function start(')[0]
 js=js.replace("fs.mkdirSync(work,{recursive:true});","").replace("fs.appendFileSync('render.log',new Date().toISOString()+' '+x+'\\n')","")
 js+=r"""
;(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true,chromiumSandbox:false,args:['--use-angle=vulkan','--enable-gpu','--disable-software-rasterizer','--disable-accelerated-2d-canvas']});
try{
 const w=640,h=360,ss=1;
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
 const modified=html.replaceAll('return mix(spectral,hue*','if(uFrequencyLog.x<0.&&D>1.)return spectral;\n  return mix(spectral,hue*')
   .replaceAll('abs(log2(D))*uFrequencyLog.x','abs(log2(D)*uFrequencyLog.x)')
   .replace('[1/Math.log2(a),1/Math.log2(b/a)]','[(window.noForcedViolet?-1:1)/Math.log2(a),1/Math.log2(b/a)]');
 if(!modified.includes('window.noForcedViolet'))throw Error('no frequency control');
 await page.route(url,route=>route.fulfill({status:200,body:modified,contentType:'text/html;charset=UTF-8'}));
 await page.goto(url,{timeout:120000});await page.waitForFunction(()=>window.portalDebug?.getState().render.ready,null,{timeout:120000});
 """
 if plain:
    js+=doc[doc.index('const cfg='):doc.index("fs.writeFileSync('stock.json'")]
    js+=f"const job={{id:'master'}},data=read('{'master' if n=='shrinking-gate' else 'take'}.json');\n"
    js+=next(line for line in doc.splitlines() if 'pull.js' in line)+'\n'
 else:
    js+=doc[doc.index('const st=await page.evaluate'):doc.index("));",doc.index('},read('))+3]
    js+="\n const data=read('"+{'wave-follow':'master','ray-chain':'final'}.get(n,'take')+".json');\n"
 js+='for(const k of '+json.dumps(keys)+'){for(const variant of [0,1]){\n await page.evaluate(b=>{window.noForcedViolet=!!b},variant);\n'
 js+= 'const img=(await page.evaluate(o=>window.stage(o),data.frames[k])).png;\n' if plain else 'const img=await page.evaluate(([v,w,ss])=>window.orbit(v,w,ss),[data[k],w,ss]);\n'
 js+='fs.writeFileSync('+json.dumps(str(result/(n+'_')))+"+k+'_'+variant+'.png',Buffer.from(img,'base64'));\n}}}finally{await browser.close()}})().catch(e=>{console.error(e.stack);process.exitCode=1})"
 f=result/(n+'.cjs')
 f.write_text(js,'utf8')
 if not all((result/f'{n}_{k}_1.png').exists() for k in keys):
    r=sp.run(['node',str(f)],cwd=d,stderr=sp.PIPE,stdout=sp.PIPE,timeout=140)
    if r.returncode:
        print(n,r.stderr.decode('utf8',errors='ignore')[:455],r.stdout.decode('utf8',errors='ignore')[:130],flush=True)
        return
 stats=[]
 for k in keys:
    a,b=[cv2.imread(str(result/f'{n}_{k}_{i}.png')) for i in (0,1)]
    diff=cv2.absdiff(a,b).max(axis=2)
    stats.append((k,round(100*np.mean(diff>8),3),diff.max().item()))
 print(n,stats,flush=True)
if __name__=='__main__':
 for n,keys in sizes.items():
    if len(sys.argv)==1 or n in sys.argv:probe(n,keys)
