from pathlib import Path
import sys,shutil,uuid
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import *
assert diffs(caps,lines)==[('replace',283,291,283,285)]
assert max(map(width,lines))<=30 and len(lines)==480
base=starts[283]
assert base==ends[282]==79898
for path in (full,project):
 saved=w/('before-'+path.name)
 if not saved.exists():shutil.copy2(path,saved)
 assert saved.read_bytes()==path.read_bytes()
target=''.join(lines[283:285]);outgoing=''.join(caps[283:291])
oldlive=json.loads((w/'live-full.json').read_text('utf8'))
assert ''.join(oldlive).count(outgoing)==1 and strip_brackets(''.join(oldlive).replace(outgoing,target))==''.join(lines)
def vb(s):return '"'+s.replace('"','""')+'"'
word=f"""Option Explicit
Dim w,fs,d,r
Set fs=CreateObject("Scripting.FileSystemObject")
Set w=GetObject(,"Word.Application")
Set d=w.Documents.Item("讲稿.docx")
If LCase(d.FullName)<>LCase(fs.GetAbsolutePathName("讲稿.docx")) Or d.ReadOnly Or d.TrackRevisions Then Err.Raise 5
Set r=d.Content.Duplicate
With r.Find
.ClearFormatting
.Text={vb(outgoing)}
.MatchWildcards=False
.MatchCase=True
.Wrap=0
If Not .Execute Then Err.Raise 5,,"Old wording not found"
End With
If r.Text<>{vb(outgoing)} Then Err.Raise 5
r.Text={vb(target)}
d.Save
WScript.Echo "Full manuscript saved"
"""
(w/'word.vbs').write_text(word,'utf-16')
dur=lambda s:Fraction(int(width(s)*2)*150,23)+30
acc=Fraction(0);newends=[]
for s in lines[283:285]:
 acc+=dur(s);newends.append(base+floor(acc+Fraction(1,2)))
offset=newends[-1]-ends[290]
bs=starts[:283]+[base,newends[0]]+[s+offset for s in starts[291:]]
es=ends[:283]+newends+[s+offset for s in ends[291:]]
assert all(es[i]==bs[i+1] for i in range(282,len(lines)-1))
seqno=list(range(285))+list(range(291,len(caps)))
root=X.fromstring(gzip.decompress(project.read_bytes()));ids={e.get('ObjectID'):e for e in root if e.get('ObjectID')}
items=root.find('CaptionDataClipTrack').find('.//TrackItems')
refs=list(items)
def nodes(i):
 ref=refs[i];item=ids[ref.get('ObjectRef')];chain=ids[item.find('.//Components').get('ObjectRef')];sub=ids[item.find('.//SubClip').get('ObjectRef')];clip=ids[sub.find('Clip').get('ObjectRef')];block=ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')]
 return item,chain,sub,clip,block
assert all(int(nodes(i)[0].findtext('.//Start') or 0)==starts[i]*T for i in range(len(refs)))
for i in range(285,291):
 items.remove(refs[i])
 for e in nodes(i):
  assert not root.xpath('.//*[@ObjectRef=$rid and not(ancestor::ProjectViewState.List)]',rid=e.get('ObjectID')),e.tag
  root.remove(e)
for i in range(283,len(lines)):
 j=seqno[i];item,_,_,clip,block=nodes(j);refs[j].set('Index',str(i))
 if i<285:
  fd=block.find('FormattedTextData');raw=base64.b64decode(fd.text);old=caps[j].encode();new=lines[i].encode();p=raw.index(old)
  assert raw.count(old)==1 and int.from_bytes(raw[p-4:p],'little')==len(old) and not any(raw[p+len(old):])
  blob=bytearray(raw[:p-4]+struct.pack('<I',len(new))+new+b'\0');blob.extend(b'\0'*(-len(blob)%4))
  struct.pack_into('<I',blob,0,len(blob)-12)
  fd.text=base64.b64encode(blob).decode();fd.set('BinaryHash',str(uuid.UUID(hashlib.md5(blob).hexdigest()[:24]+f'{len(blob)+12:08x}')))
 item.find('.//Start').text=str(bs[i]*T);item.find('.//End').text=str(es[i]*T)
 assert clip.findtext('.//InPoint')=='0';clip.find('.//OutPoint').text=str((es[i]-bs[i])*T)
seq=next(x for x in root.findall('Sequence') if x.findtext('Name')=='传送门')
z=seq.find('./Node/Properties/Monitor.ProgramZoomOut')
if z is not None and z.text==str(ends[-1]*T):z.text=str(es[-1]*T)
out=w/'staged.prproj';out.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
want=list(zip(bs,es,lines));(w/'expected.json').write_text(json.dumps(want,ensure_ascii=False),'utf8')
assert [(int(a)//T,int(b)//T,dec(base64.b64decode(v))) for a,b,v in get(out)]==want
print('new frame boundaries',base,newends,'offset',offset)

