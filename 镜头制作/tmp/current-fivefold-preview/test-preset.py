from pathlib import Path
import os,re
w=Path(__file__).resolve().parent
ascii_dir=Path(os.environ['TEMP'])/'portal_fivefold_export'
ascii_dir.mkdir(exist_ok=True)
from preset import src
base=src.read_bytes()
def rewrite(b,key,field,val):
 key=key.encode(); field=field.encode()
 return re.sub(rb'(<ParamIdentifier>'+key+rb'</ParamIdentifier>(?:(?!</ExporterParam>)[\s\S])*?<'+field+rb'>)([^<]*)(</'+field+rb'>)',lambda m:m[1]+val.encode()+m[3],b,count=1)
for name,changes in [('stock',[]),('cap',[('ADBECaptionsExportOption','2')]),('fast',[('ADBECaptionsExportOption','2'),('ADBEVideoFPS','21168000000'),('ADBEVideoTargetBitrate','4.'),('ADBEVideoMaxBitrate','8.')])]:
 b=base
 if name=='fast':
  b=b.replace(b'<ParamArbData>fwAAAA==</ParamArbData>',b'<ParamArbData>AAAAAA==</ParamArbData>',1)
  b=rewrite(b,'ADBEVideoFPS','ParamIsDisabled','false')
 for key,val in changes:b=rewrite(b,key,'ParamValue',val)
 (ascii_dir/f'{name}.epr').write_bytes(b)
q=(w/'short.jsx').read_text('utf-8-sig')
for name in ['stock','cap','fast']:
 (w/f'test-{name}.jsx').write_text(q.replace("dir+'preview-2.epr'","'"+str((ascii_dir/f'{name}.epr').as_posix())+"'").replace('short-2.mp4','test-'+name+'.mp4'),'utf8')
