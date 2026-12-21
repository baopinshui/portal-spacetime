from pathlib import Path
import sys, uuid, shutil
from docx.oxml import parse_xml
from docx.text.paragraph import Paragraph
w = Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import *

def live_paras(name):
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','pkg':'http://schemas.microsoft.com/office/2006/xmlPackage'}
    xml=X.parse(str(w/(name+'.xml')))
    paras=xml.xpath('//pkg:part[@pkg:name="/word/document.xml"]//w:body/w:p',namespaces=ns)
    return [Paragraph(parse_xml(X.tostring(p)),None).text for p in paras]

assert live_paras('lines')==[p.text for p in d.paragraphs]
old_full=live_paras('full')
assert old_doc==old_full and strip_brackets(''.join(old_full))==''.join(caps)
changes=diffs(caps,lines)
assert changes==[('replace',397,398,397,399)] and max(map(width,lines))<=30
for file in (project,full):
    backup=w/('before-'+file.name)
    if not backup.exists():shutil.copy2(file,backup)
    assert backup.read_bytes()==file.read_bytes()

def literal(s):return '"'+s.replace('"','""')+'"'
word=['Option Explicit','Dim w,d,fs,r,span','Set fs=CreateObject("Scripting.FileSystemObject")','Set w=GetObject(,"Word.Application")','Set d=w.Documents.Item("讲稿.docx")','If LCase(d.FullName)<>LCase(fs.GetAbsolutePathName("讲稿.docx")) Or d.ReadOnly Or d.TrackRevisions Then Err.Raise 5']
expected_full=old_full[:]
for _,a,b,c,e in changes:
    old=''.join(caps[a:b]); new=''.join(lines[c:e])
    matches=[i for i,p in enumerate(old_full) if old in p]
    assert len(matches)==1 and old_full[matches[0]].count(old)==1
    expected_full[matches[0]]=expected_full[matches[0]].replace(old,new)
    word+=['Set r=d.Content.Duplicate','With r.Find','.ClearFormatting','.Text='+literal(old),'.MatchWildcards=False','.MatchCase=True','.Wrap=0','If Not .Execute Then Err.Raise 5,,"Old text missing"','End With','If r.Text<>'+literal(old)+' Then Err.Raise 5']
    for _,i,j,k,l in reversed(diffs(old,new)):
        word += [f'Set span=d.Range(r.Start+{i},r.Start+{j})', 'If span.Text<>'+literal(old[i:j])+' Then Err.Raise 5', 'span.Text='+literal(new[k:l])]
word+=['d.Save','WScript.Echo "Full manuscript saved"']
(w/'word.vbs').write_text('\r\n'.join(word),'utf-16')
assert strip_brackets(''.join(expected_full))==''.join(lines)
(w/'expected-full.json').write_text(json.dumps(expected_full,ensure_ascii=False),'utf8')

root=X.fromstring(gzip.decompress(project.read_bytes()))
ids={x.get('ObjectID'):x for x in root if x.get('ObjectID')}
items=root.find('CaptionDataClipTrack').find('.//TrackItems')
refs=list(items)
def nodes(ref):
    item=ids[ref.get('ObjectRef')]
    chain=ids[item.find('.//Components').get('ObjectRef')]
    sub=ids[item.find('.//SubClip').get('ObjectRef')]
    clip=ids[sub.find('Clip').get('ObjectRef')]
    block=ids[item.find('BlockVector/BlockVectorItem').get('ObjectRef')]
    return item,chain,sub,clip,block
def fresh(ref):
    group=copy.deepcopy(nodes(ref)); first=max(map(int,ids))+1
    lookup={n.get('ObjectID'):str(first+i) for i,n in enumerate(group)}
    for n in group:
        n.set('ObjectID',lookup[n.get('ObjectID')]);ids[n.get('ObjectID')]=n
        for v in n.iter():
            if v.get('ObjectRef') in lookup:v.set('ObjectRef',lookup[v.get('ObjectRef')])
            if v.tag=='ClipID':v.text=str(uuid.uuid4())
        root.append(n)
    ref=copy.deepcopy(ref);ref.set('ObjectRef',group[0].get('ObjectID'))
    return ref
assert [int(nodes(r)[0].findtext('.//Start') or 0)//T for r in refs]==starts
target=[]; timing=[];shift=0;last=0
for _,a,b,c,e in changes:
    target.extend(refs[last:a])
    timing.extend((starts[i]+shift,ends[i]+shift) for i in range(last,a))
    assert c==len(target)
    target.extend(refs[a:b]);target.extend(fresh(refs[b-1]) for _ in range(e-c-(b-a)))
    base=starts[a]+shift;total=Fraction(0);left=base
    for line in lines[c:e]:
        total+=Fraction(int(width(line)*2)*150,23)+30
        right=base+floor(total+Fraction(1,2));timing.append((left,right));left=right
    shift=left-ends[b-1];last=b
target.extend(refs[last:]);timing.extend((starts[i]+shift,ends[i]+shift) for i in range(last,len(caps)))
assert timing[:397]==list(zip(starts[:397],ends[:397]))
assert all(timing[i][1]==timing[i+1][0] for i in range(396,len(timing)-1))
items[:]=target
for i,(r,t,(a,b)) in enumerate(zip(target,lines,timing)):
    if i<397:continue
    item,_,_,clip,block=nodes(r);r.set('Index',str(i))
    blob=block.find('FormattedTextData');raw=base64.b64decode(blob.text)
    old=dec(raw)
    if old!=t:
        needle=old.encode();p=raw.index(needle);val=t.encode()
        assert raw.count(needle)==1 and int.from_bytes(raw[p-4:p],'little')==len(needle) and not any(raw[p+len(needle):])
        content=bytearray(raw[:p-4]+struct.pack('<I',len(val))+val+b'\0');content.extend(b'\0'*(-len(content)%4))
        struct.pack_into('<I',content,0,len(content)-12)
        blob.text=base64.b64encode(content).decode();blob.set('BinaryHash',str(uuid.UUID(hashlib.md5(content).hexdigest()[:24]+f'{len(content)+12:08x}')))
    item.find('.//Start').text=str(a*T);item.find('.//End').text=str(b*T)
    assert clip.findtext('.//InPoint')=='0';clip.find('.//OutPoint').text=str((b-a)*T)
seq=next(x for x in root.findall('Sequence') if x.findtext('Name')=='传送门')
for n in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
    if n.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
        dur=n.find('OriginalDuration')
        if dur is not None and (int(dur.text)==ends[-1]*T or int(dur.text)<timing[-1][1]*T):dur.text=str(timing[-1][1]*T)
zoom=seq.find('./Node/Properties/Monitor.ProgramZoomOut')
if zoom is not None and zoom.text==str(ends[-1]*T):zoom.text=str(timing[-1][1]*T)
stage=w/'staged.prproj';stage.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
want=[(a,b,t) for (a,b),t in zip(timing,lines)]
assert len(want)==len(lines)==len(target) and [(int(a)//T,int(b)//T,dec(base64.b64decode(v))) for a,b,v in get(stage)]==want
(w/'expected.json').write_text(json.dumps(want,ensure_ascii=False),'utf8')
print('Prepared',len(lines),'captions',timing[397:399], 'old interval', (starts[397], ends[397]),'new end',timing[-1][1])
