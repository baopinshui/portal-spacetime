from pathlib import Path
d=Path('tmp/bound-fractal');p=Path('tmp/cone-development')
s=(p/'render.cjs').read_text(encoding='utf-8-sig')
s=s[:s.index('await ev("window.rayDesk')]+s[s.index("const info=await ev('startOrbit"):]
s=s.replace("fs.readFileSync(path.join(dir,'patch.js'),'utf8')+'\\n'+", "")
s=s.replace("out=path.join(dir,'delivery')","out=path.join(dir,process.argv.includes('--scout')?'scout':'delivery')")
s=s.replace("if(!check&&fs.existsSync(fname))continue;","if(!check&&!process.argv.includes('--scout')&&fs.existsSync(fname))continue;")
s=s.replace("'window.orbitFrame('+i+')'","(process.argv.includes('--scout')?'window.scout(':'window.orbitFrame(')+i+')'")
s=s.replace("const notes=[];","if(process.argv.includes('--scout')){frames.length=0;frames.push(...Array.from({length:36},(_,i)=>i));}\nconst notes=[];")
s=s.replace("if(check||i%60===0)","if(check||process.argv.includes('--scout')||i%60===0)")
(d/'render.cjs').write_text(s,encoding='utf8')
s=(p/'insert.jsx').read_text(encoding='utf-8-sig').replace('a=26836,b=27088','a=27088,b=27578').replace('第二节_锥形奇点与局部展开','第二节_二维束缚测地线与门内临界像').replace('第二节_薄门面与固有长度_翻纸环绕','第二节_锥形奇点与局部展开').replace('verified 26836-27088','verified 27088-27578')
(d/'insert.jsx').write_text(s,encoding='utf8')
(d/'check.jsx').write_text(s[:s.index(' var found=p.rootItem')].replace('if(!src.exists||p.path','if(p.path')+'return "V1 27088-27578 clear";})();',encoding='utf8')
