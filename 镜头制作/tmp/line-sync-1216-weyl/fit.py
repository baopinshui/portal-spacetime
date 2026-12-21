import sys,uuid,hashlib,base64,struct,gzip,json,os,shutil
from pathlib import Path
from lxml import etree as E
w=Path(__file__).resolve().parent;B=w.parents[1];pr=B/'剪辑/传送门.prproj'
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions,dec
sys.path.insert(0,'tmp/caption-font')
from scancap import get,f
cues=json.loads((w/'cues.json').read_text('utf8'))
def offset(s,tb,i):
 a=f.field_slots(s,tb)[0][i][0]
 return a+f.u32(s,a)
def fit(s,kern=0,size=0):
 raw=bytearray(s)
 p=12+f.u32(s,12);t=offset(s,p,0);runs=offset(s,t,0);r=runs+4+f.u32(s,runs+4);u=offset(s,r,1)
 fld,(vt,vs,obj)=f.field_slots(s,u)
 assert (u,vt,vs,obj)==(344,296,48,24) and 7 not in fld
 assert f.u32(s,runs)==1 and abs(f.f32(s,fld[1][0])-40.975)<0.001
 if kern:
  # Append one attribute slot, keep the existing colour/gradient and string references valid.
  raw[u+obj:u+obj]=struct.pack('<f',kern)
  struct.pack_into('<H',raw,vt+2,obj+4);struct.pack_into('<H',raw,vt+4+7*2,obj)
  for slot in [f.field_slots(s,r)[0][0][0],fld[21][0],fld[4][0]]:
   assert slot+f.u32(s,slot)>=u+obj
   struct.pack_into('<I',raw,slot,f.u32(s,slot)+4)
  for slot in (220,228):
   assert f.vtable_of(s,slot)==(378,10,8)
   struct.pack_into('<i',raw,slot,f.i32(s,slot)-4)
  struct.pack_into('<I',raw,0,len(raw)-12)
  a,b=f.decode_payload(s);b['kerning']=float(kern)
  assert f.decode_payload(bytes(raw))[1]==b
 if size:struct.pack_into('<f',raw,fld[1][0],size)
 assert dec(raw)==dec(s)
 return bytes(raw)
def assign(el,s):
 el.text=base64.b64encode(s).decode('ascii')
 el.set('BinaryHash',str(uuid.UUID(hashlib.md5(s).hexdigest()[:24]+f'{len(s)+12:08x}')))
def write(path,root):path.write_bytes(gzip.compress(E.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
def generate():
 prev=pr.read_bytes();r=E.fromstring(gzip.decompress(prev))
 els,_=get(r);s=base64.b64decode(els[476].text)
 assert dec(s)==cues[476][2]
 if '--test' in sys.argv:
  samples=[(-50,0),(-54,0),(-58,0),(-62,0),(-68,0),(-76,0),(0,38.5),(0,38),(0,37)]
  q=[]
  for j,args in enumerate(samples):
   assign(els[476+j],fit(s,*args))
   q.append([cues[476+j][0]+10,*args])
  (w/'fit-samples.json').write_text(json.dumps(q))
  write(w/'layout-test.prproj',r)
  print(q)
 else:
  assert (w/'closefit-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
  assert [list(z) for z in captions(pr)]==cues
  save=w/'before-fit.prproj'
  if not save.exists():save.write_bytes(prev)
  assert save.read_bytes()==prev
  args=(float(sys.argv[1]),float(sys.argv[2]))
  assign(els[476],fit(s,*args))
  out=w/'single-line.prproj';write(out,r)
  assert captions(pr)==captions(out)
  orig=E.fromstring(gzip.decompress(prev))
  diffs=[n.tag for n,m in zip(orig,r) if E.tostring(n)!=E.tostring(m)]
  assert diffs==['Block'],diffs
  print('changed single cue',dec(s),args)
  shutil.copy2(out,w/'ready.prproj')
  assert pr.read_bytes()==prev
  os.replace(w/'ready.prproj',pr)
if __name__=='__main__':generate()
