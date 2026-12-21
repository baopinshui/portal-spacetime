import pathlib,json,gzip,struct,hashlib,time
import numpy as np
from export_results import fine_bounds
FOLDER=pathlib.Path(__file__).resolve().parents[1]/'examples'/'elastic-results'
for file in FOLDER.glob('*.psolid.gz'):
 start=time.perf_counter();raw=gzip.decompress(file.read_bytes());n=struct.unpack_from('<I',raw,8)[0];m=json.loads(raw[12:12+n]);metaFile=file.with_name(file.name.replace('.psolid.gz','.metadata.json'));old=json.loads(metaFile.read_text(encoding='utf8'))
 if 'fineBounds' in m['arrays']:continue
 def arr(key):
  a=m['arrays'][key];return np.frombuffer(raw,offset=12+n+a['offset'],count=a['bytes']//4,dtype=a['dtype']).reshape(a['shape'])
 fine=fine_bounds(arr('qstrain'),m['start']+np.arange(m['frames'])*m['dt'],m['c'],arr('triangles'));m.update(fineBlockFrames=6,fineBlocks=fine.shape[1],patches=fine.shape[2]);m['arrays']['fineBounds']={'offset':len(raw)-12-n,'shape':list(fine.shape),'dtype':'float32','bytes':fine.nbytes};head=json.dumps(m,ensure_ascii=False,separators=(',',':')).encode();tmp=file.with_suffix('.new')
 with gzip.open(tmp,'wb',compresslevel=3) as f:f.write(b'PSOLID01'+struct.pack('<I',len(head))+head);f.write(memoryview(raw)[12+n:]);f.write(fine.tobytes())
 tmp.replace(file);old.update(m);old['compressedBytes']=file.stat().st_size;old['sha256']=hashlib.sha256(file.read_bytes()).hexdigest();metaFile.write_text(json.dumps(old,ensure_ascii=False,indent=2),encoding='utf8');print(file.name,round(time.perf_counter()-start,2),flush=True)
