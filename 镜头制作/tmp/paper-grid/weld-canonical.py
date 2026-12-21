from pathlib import Path
import sys
d=Path('tmp/paper-grid');sys.path.insert(0,str(Path('tmp/seam-audit').resolve()))
from weld import weld
for path in [Path('embedding/paper-render.js'), Path('portal_embedding_studio.html')]:
 h=path.read_bytes()
 windows=b'\r\n' in h
 s=h.decode('utf8').replace('\r\n','\n')
 # The shared film renderer builds one collar, the production edit has two.
 marker="  range('rim',()=>{"
 assert s.count(marker)==1
 sentinel="  for(const upper of [true,false])"
 s=weld(s.replace(marker,sentinel,1)).replace(sentinel,marker,1)
 s=s.replace('uv.x>max(.0038,build.z) || uv.y>build.y','(build.z<1. && uv.x>max(.0038,build.z)) || (build.y<1. && uv.y>build.y)').replace('uv.x>band || uv.y>build.y','(band<1. && uv.x>band) || (build.y<1. && uv.y>build.y)')
 assert 'ranges.cutSheet' in s and 'cut<1. && abs(leaf)' in s
 path.write_bytes((s.replace('\n','\r\n') if windows else s).encode('utf8'))
