from pathlib import Path
import os
root=Path('tmp');work=root/'editorial1129';patch=root/'cone-development/patch.js'
orig=patch.read_text(encoding='utf-8-sig')
line=next(l for l in orig.splitlines() if "fillText('对称半片的局部展开'" in l)
(work/'patch-before.js').write_bytes(patch.read_bytes())
patch.write_text(orig.replace(line+'\n',''),encoding='utf8')
for folder,count in [('cone-development',252),('bound-fractal',490)]:
 d=root/folder;out=work/folder;out.mkdir(exist_ok=True)
 for i in range(count):
  if (i>=157 if folder=='cone-development' else i<59):continue
  file=f'f{i:04d}.jpg'
  os.link((d/'delivery'/file).resolve(),(out/file).resolve())
 s=(d/'render.cjs').read_text(encoding='utf-8-sig')
 s=s.replace("out=path.join(dir,'delivery')","out=path.join(dir,'../editorial1129/cone-development')").replace("out=path.join(dir,process.argv.includes('--scout')?'scout':'delivery')","out=path.join(dir,'../editorial1129/bound-fractal')").replace("const dir=__dirname","const dir=path.resolve(__dirname,'../"+folder+"')")
 (work/(folder+'.cjs')).write_text(s,encoding='utf8')
