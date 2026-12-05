from pathlib import Path
d=Path('tmp/seam-audit');q=d/'fold'
(q/'views.cjs').write_bytes((d/'paper'/'probe.cjs').read_bytes())
for k,p in [('base',Path('tmp/desk-develop/desk.html')),('fix',q/'desk.html')]:
 (q/(k+'.html')).write_bytes(p.read_bytes());(q/(k+'.js')).write_bytes((q/'scene.js').read_bytes())
