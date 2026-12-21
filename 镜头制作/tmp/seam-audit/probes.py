from pathlib import Path
import sys
d=Path('tmp/seam-audit')
for source,out in [('desk-side','grid'),('desk-soft-rim','paper')]:
 b=Path('tmp')/source;d1=d/out;d1.mkdir(exist_ok=True)
 r=(b/'render.cjs').read_text(encoding='utf-8-sig')
 r=r.replace("const dir=__dirname,prof=", "const args=process.argv.slice(2),mode=args[0],frames=args.slice(1).map(Number);const dir=__dirname,prof=")
 r=r.replace("file=path.join(dir,'desk.html')","file=path.join(dir,mode+'.html')")
 r=r.replace("'--use-angle=vulkan'", "...(mode.includes('cpu')?['--disable-accelerated-2d-canvas']:[]),'--use-angle='+(mode.includes('d3d')?'d3d11':'vulkan')")
 r=r.replace("'scene.js'","mode+'.js'").replace("../desk-descend-close/title.png","../../desk-descend-close/title.png")
 a=r.index('const check=');bidx=r.index('ws.close();',a);r=r[:a]+'''for(const n of frames){const value=await ev('FN('+n+').toDataURL("image/png").split(",")[1]');fs.writeFileSync(path.join(dir,mode+n+'.png'),Buffer.from(value,'base64'));}
'''.replace('FN','drawProperties' if out=='grid' else 'drawNext')+r[bidx:]
 (d1/'probe.cjs').write_text(r,encoding='utf8')
 for mode in ['base','cpu','d3d','nomsaa','cpud3d']:
  html=(b/'desk.html').read_text(encoding='utf-8-sig')
  if mode=='nomsaa':html=html.replace('antialias:true','antialias:false')
  (d1/(mode+'.html')).write_text(html,encoding='utf8')
  (d1/(mode+'.js')).write_bytes((b/'scene.js').read_bytes())
