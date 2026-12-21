from pathlib import Path
from zipfile import ZipFile
from lxml import etree as X
from fractions import Fraction
import shutil,uuid,hashlib,unicodedata,json
D=Path('tmp/time-machine-pr-text')
h=(D/'read_caps.py').read_text('utf-8-sig')
exec(h[:h.index("print('screens'")])
project=scancap.p
full=B/'讲稿.docx';words=B/'讲稿_一行一屏.docx';srt=B/'剪辑/传送门_字幕.srt'
for f in [project,full,words,srt]:shutil.copy2(f,D/('before-'+f.name))
tr=json.loads((B/'tmp/time-machine-flyby/track.json').read_text('utf8'))
value=f"{tr['flyby']/24:.2f}"
assert value=='9.82' and caps[195].count('=  s')==1
text=caps[195].replace('=  s','='+value+'s')
cut=text.index('，')+1
out=caps[:]
out[195]=text[:cut];out[196]=text[cut:]+caps[196]
def w(t):return sum(.5 if c.isascii() and c.isalpha() else 1 for c in t if unicodedata.category(c)[0] not in 'PZC')
assert max(map(w,out))<=30
expected=[p.text for p in d.paragraphs];old=expected[:]
mods={140:out[133],141:None,191:out[181],206:out[194],207:out[195],208:out[196],**dict.fromkeys(range(209,214))}
for i,t in mods.items():expected[i]=t
expected=[t for t in expected if t is not None]
def quote(t):return '"'+t.replace('"','""')+'"'
vbs=['Option Explicit','Dim w,d,r,q,pos','Set w=GetObject(,"Word.Application")','Set d=w.Documents.Item("讲稿_一行一屏.docx")','If LCase(d.FullName)<>LCase("D:\\传送门\\讲稿_一行一屏.docx") Then Err.Raise 5']
for i in sorted(mods,reverse=True):
 vbs+=['Set r=d.Paragraphs('+str(i+1)+').Range.Duplicate',f'If Left(r.Text,Len(r.Text)-1)<>{quote(old[i])} Then Err.Raise 5,,"稿件变化 {i}"']
 if mods[i] is None:vbs+=['r.Delete'];continue
 vbs+=['pos=r.Start']
 for op,j,k,l,m in reversed(difflib.SequenceMatcher(None,old[i],mods[i],autojunk=False).get_opcodes()):
  if op!='equal':vbs+=[f'Set q=d.Range(pos+{j},pos+{k})',f'q.Text={quote(mods[i][l:m])}']
vbs+=['d.Save','WScript.Echo "saved"']
(D/'apply.vbs').write_text('\r\n'.join(vbs),'utf-16')
(D/'expected.json').write_text(json.dumps(expected,ensure_ascii=False),'utf8')
# Rebuild source strings independently, keeping Word enumeration and parentheticals.
normalized=[labels.get(i,'')+strip_brackets(mods.get(i,t) or '') for i,t in enumerate(old)]
assert [s for p in normalized for s in p.split('\n') if s.strip()]==out
from itertools import accumulate
from bisect import bisect_right
with ZipFile(full) as z,ZipFile(D/full.name,'w') as y:
 for e in z.infolist():
  data=z.read(e)
  if e.filename=='word/document.xml':
   root=X.fromstring(data);ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
   for idx in [11,12]:
    nodes=root.xpath('./w:body/w:p',namespaces=ns)[idx].xpath('./w:r/w:t',namespaces=ns)
    txt=''.join(n.text or '' for n in nodes)
    if idx==11:
     assert txt.count(old[191])==1
     new=txt.replace(old[191],out[181])
    else:
     anchor=''.join(old[206:214]);assert txt.count(anchor)==1
     new=txt.replace(anchor,''.join(out[194:197]))
    starts=[0]+list(accumulate(len(n.text or '') for n in nodes))
    for op,i,j,k,l in reversed(difflib.SequenceMatcher(None,txt,new,autojunk=False).get_opcodes()):
     if op=='equal':continue
     a0=bisect_right(starts,i)-1
     if i==j:
      n=nodes[a0];x=i-starts[a0];n.text=(n.text or '')[:x]+new[k:l]+(n.text or '')[x:];continue
     for q in range(bisect_right(starts,j-1)-1,a0-1,-1):
      n=nodes[q];x=max(0,i-starts[q]);u=min(starts[q+1],j)-starts[q];n.text=(n.text or '')[:x]+(new[k:l] if q==a0 else '')+(n.text or '')[u:]
    assert ''.join(n.text or '' for n in nodes)==new
   data=X.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
  y.writestr(e,data)
assert strip_brackets(''.join(p.text for p in Document(D/full.name).paragraphs))==''.join(out)
r=X.fromstring(gzip.decompress(project.read_bytes()))
ids={e.get('ObjectID'):e for e in r if e.get('ObjectID')}
refs=r.find('CaptionDataClipTrack').findall('.//TrackItems/TrackItem')
T=4233600000
start=int(a[195][0])//T;end=int(a[196][1])//T
dur=lambda t:Fraction(int(w(t)*2)*150,23)+30
mid=start+round((end-start)*dur(out[195])/(dur(out[195])+dur(out[196])))
for i,left,right in [(195,start,mid),(196,mid,end)]:
 item=ids[refs[i].get('ObjectRef')]
 block=ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')]
 fd=block.find('FormattedTextData');raw=base64.b64decode(fd.text);bs=caps[i].encode();b=out[i].encode()
 pos=raw.index(bs);assert raw.count(bs)==1 and int.from_bytes(raw[pos-4:pos],'little')==len(bs) and not any(raw[pos+len(bs):])
 payload=bytearray(raw[:pos-4]+struct.pack('<I',len(b))+b+b'\0')
 payload.extend(b'\0'*(-len(payload)%4));struct.pack_into('<I',payload,0,len(payload)-12)
 fd.text=base64.b64encode(payload).decode();fd.set('BinaryHash',str(uuid.UUID(hashlib.md5(payload).hexdigest()[:24]+f'{len(payload)+12:08x}')))
 item.find('.//Start').text=str(left*T);item.find('.//End').text=str(right*T)
 clip=ids[ids[item.find('.//SubClip').get('ObjectRef')].find('Clip').get('ObjectRef')]
 clip.find('.//OutPoint').text=str(int(clip.findtext('.//InPoint'))+(right-left)*T)
dest=D/project.name;dest.write_bytes(gzip.compress(X.tostring(r,encoding='UTF-8',xml_declaration=True),mtime=0))
rows=get(dest)
assert [dec(base64.b64decode(t[2])) for t in rows]==out
assert rows[:195]==a[:195] and rows[197:]==a[197:] and rows[195][0]==a[195][0] and rows[196][1]==a[196][1]
def stamp(t):
 ms=(int(t)//T*1000+30)//60
 return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
(D/srt.name).write_bytes(('\r\n\r\n'.join(f'{i+1}\r\n{stamp(x[0])} --> {stamp(x[1])}\r\n{t}' for i,(x,t) in enumerate(zip(rows,out)))+'\r\n').encode('utf-8-sig'))
print(value,mid,len(out),out[195:197])

