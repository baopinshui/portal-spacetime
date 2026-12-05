from pathlib import Path
import json,os

w=Path(__file__).resolve().parent
c=Path(os.environ['TEMP'])/'portal-ch6-light-approach'
old=c.parent/'portal-ch6-matched-return'
source=(w.parent/'chapter-six-embedded-return/right.js').read_text('utf8')
for a,b in [
    ('m=ease(k,22,94), move=ease(k,0,115), p=route[k]', 'm=1-ease(k,18,103), move=1-ease(k,0,110), p=route[0]'),
    ('angle=p.phi-.83','angle=window.phi[k]-.83'),
    ('a=ease(k,83,111)','a=1-ease(k,8,45)'),
    ('approach=ease(k,56,182), escape=ease(k,556,669)','approach=1-ease(k,0,88), escape=1'),
    ('W=k>=75?960:1920','W=960'),('tip=ease(k,105,130)','tip=1-ease(k,0,40)')]:
    assert a in source
    source=source.replace(a,b)
(c/'up.js').write_text(source,'utf8')
route=json.loads((c/'route.json').read_text())
prev=json.loads((old/'route.json').read_text())['frames'][-1]
frames=[0,50,86,108,150,215,315,400,429,446,460,477,492,520,582,685,740,850,885]
for mode,base in [('up','chapter-six-uniform-return'),('paper','chapter-six-gate-pixels')]:
    s=(w.parent/base/'desk.cjs').read_text('utf8').split('await ev(fs.readFileSync')[0]
    s=s.replace('portal-ch6-uniform-return',c.name).replace('portal-ch6-gate-pixels',c.name)
    if mode=='up':
        s+="await ev(fs.readFileSync(path.join(cache,'up.js'),'utf8')+';window.phi='+%s+';void prepareReturn('+%s+')');\n"%(json.dumps(json.dumps([f['phi'] for f in route['frames'][:110]])),json.dumps(json.dumps([prev])))
    else:
        s+="""const shot=fs.readFileSync(path.resolve(dir,'../chapter-six-paper-question/shot.js'),'utf8').replace('window.splitDesk=','window.paperBack=backdrop;window.splitDesk=');
await ev(shot+';setupDesk('+fs.readFileSync(path.resolve(dir,'../chapter-six-axis-flight/math.json'),'utf8')+')');
await ev(fs.readFileSync(path.join(dir,'paper.js'),'utf8')+';void prepareSheet('+fs.readFileSync(path.join(cache,'route.json'),'utf8')+','+fs.readFileSync(path.join(cache,'rays.json'),'utf8')+')');
"""
    subset=([i for i in frames if i<110] if mode=='up' else [i for i in frames if i>=68])
    s+=f"""const out=path.join(cache,'{mode}');fs.mkdirSync(out,{{recursive:true}});
const ks=process.argv.includes('--scout')?{json.dumps(subset)}:Array.from({{length:{110 if mode=='up' else 886-68}}},(_,i)=>i+{0 if mode=='up' else 68});
for(const k of ks){{
 const f=path.join(out,'f'+String(k).padStart(4,'0')+'.jpg');
 if(fs.existsSync(f)&&!process.argv.includes('--force'))continue;
 const jpg=await ev('{('returnFrame('+ "'+k+'" +').jpg') if mode=='up' else ('paperFrame('+ "'+k+'" +')')}');
 fs.writeFileSync(f,Buffer.from(jpg,'base64'));
 if(k%150===0)console.log(k);
}}
ws.close();
}}finally{{chrome.kill()}}
}})().catch(e=>{{console.error(e);process.exit(1)}});
"""
    (w/f'{mode}.cjs').write_text(s,'utf8')
