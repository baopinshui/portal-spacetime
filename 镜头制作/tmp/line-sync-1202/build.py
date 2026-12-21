from pathlib import Path
from fractions import Fraction
from zipfile import ZipFile
import hashlib, uuid, shutil, unicodedata
from lxml import etree as X

D = Path('tmp/line-sync-1202')
helpers = (D/'read_caps.py').read_text('utf8')
exec(helpers[:helpers.index("print('screens'")])
full = B/'讲稿.docx'
project = scancap.p
srt = B/'剪辑/传送门_字幕.srt'
for f in (source, full, project, srt):
    shutil.copy2(f,D/('before-'+f.name))

ns = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with ZipFile(full) as src, ZipFile(D/full.name,'w') as dst:
    for entry in src.infolist():
        data=src.read(entry)
        if entry.filename=='word/document.xml':
            tree=X.fromstring(data)
            paras=tree.xpath('./w:body/w:p',namespaces=ns)
            for index,new in [(11,groups[10]),(12,groups[11])]:
                nodes=paras[index].xpath('./w:r/w:t',namespaces=ns)
                charmap=[(n,i) for n in nodes for i in range(len(n.text or ''))]
                old=''.join(n.text or '' for n in nodes)
                assert old[:8]==new[:8] and old[-12:]==new[-12:]
                for op,a0,b0,k,l in reversed(difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes()):
                    if op=='equal':continue
                    node,start=charmap[a0]
                    for n,offset in reversed(charmap[a0:b0]):
                        n.text=n.text[:offset]+n.text[offset+1:]
                    node.text=node.text[:start]+new[k:l]+node.text[start:]
                assert ''.join(n.text or '' for n in nodes)==new
            data=X.tostring(tree,encoding='UTF-8',xml_declaration=True,standalone=True)
        dst.writestr(entry,data)
full_paras=[p.text for p in Document(D/full.name).paragraphs]
assert strip_brackets(''.join(full_paras))==''.join(lines)
assert [i for i,(x,y) in enumerate(zip(full_paras, [p.text for p in Document(full).paragraphs])) if x!=y]==[11,12]

# The earlier edited sequence deliberately combines these two unchanged source lines.
assert ''.join(lines[133:135])==caps[133]
lines=lines[:133]+[caps[133]]+lines[135:]
width=lambda t:sum(.5 if c.isascii() and c.isalpha() else 1 for c in t if unicodedata.category(c)[0] not in 'PZC')
dur=lambda t:Fraction(int(width(t)*2)*150,23)+30
assert max(map(width,lines))<=30
rows=sorted(a,key=lambda t:int(t[0]));T=4233600000
first=next(i for i,(x,y) in enumerate(zip(caps,lines)) if x!=y)
base=int(rows[first][0])//T
assert base==48153
phase=[Fraction(i,46) for i in range(-23,23)]
acc=Fraction(0)
for j in range(first,len(caps)):
    # The existing second cue was timed with its four original Latin letters.
    acc+=dur(caps[j])+(Fraction(600,23) if j==169 else 0)
    phase=[f for f in phase if base+int(f+acc+Fraction(1,2))==int(rows[j][1])//T]
assert phase
root=X.fromstring(gzip.decompress(project.read_bytes()))
ids={x.get('ObjectID'):x for x in root if x.get('ObjectID')}
items=root.find('CaptionDataClipTrack').find('.//TrackItems')
refs=sorted(items,key=lambda e:int(ids[e.get('ObjectRef')].findtext('.//Start')))
order=[None]*len(lines)
used=set()
for op,i,j,k,l in difflib.SequenceMatcher(None,caps,lines,autojunk=False).get_opcodes():
    for orig,target in zip(range(i,j),range(k,l)):
        order[target]=orig
        used.add(orig)
spare=iter(i for i in range(len(refs)) if i not in used)
for k,v in enumerate(order):
    if v is None:order[k]=next(spare)
unused=list(spare)
def nodes(ref):
    item=ids[ref.get('ObjectRef')]
    chain=ids[item.find('.//Components').get('ObjectRef')]
    sub=ids[item.find('.//SubClip').get('ObjectRef')]
    clip=ids[sub.find('Clip').get('ObjectRef')]
    block=ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')]
    return item,chain,sub,clip,block
for ref in refs: items.remove(ref)
for i in order:items.append(refs[i])
for i in unused:
    for el in nodes(refs[i]):
        assert not [x for x in root.xpath('//*[@ObjectRef=$v]',v=el.get('ObjectID')) if not x.xpath('ancestor::ProjectViewState.List')]
        root.remove(el)
acc=phase[0];last=base
for i in range(first,len(lines)):
    ref=refs[order[i]];ref.set('Index',str(i))
    item,chain,sub,clip,block=nodes(ref)
    fd=block.find('FormattedTextData')
    raw=base64.b64decode(fd.text);old=dec(raw)
    if lines[i]!=old:
        bs=old.encode();pos=raw.index(bs);b=lines[i].encode()
        assert raw.count(bs)==1 and int.from_bytes(raw[pos-4:pos],'little')==len(bs) and not any(raw[pos+len(bs):])
        payload=bytearray(raw[:pos-4]+struct.pack('<I',len(b))+b+b'\0')
        payload.extend(b'\0'*(-len(payload)%4));struct.pack_into('<I',payload,0,len(payload)-12)
        fd.text=base64.b64encode(payload).decode()
        fd.set('BinaryHash',str(uuid.UUID(hashlib.md5(payload).hexdigest()[:24]+f'{len(payload)+12:08x}')))
    acc+=dur(lines[i]);end=base+int(acc+Fraction(1,2))
    item.find('.//Start').text=str(last*T);item.find('.//End').text=str(end*T)
    assert clip.findtext('.//InPoint')=='0'
    clip.find('.//OutPoint').text=str((end-last)*T);last=end
seq=next(x for x in root.findall('Sequence') if x.findtext('Name')=='传送门')
for el in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
    if el.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID') and el.findtext('OriginalDuration')==rows[-1][1]:
        el.find('OriginalDuration').text=str(last*T)
z=seq.find('./Node/Properties/Monitor.ProgramZoomOut')
if z.text==rows[-1][1]:z.text=str(last*T)
out=D/project.name;out.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
tested=get(out)
assert [dec(base64.b64decode(x[2])) for x in tested]==lines
assert tested[:first]==rows[:first] and all(x[1]==y[0] and int(x[1])%T==0 for x,y in zip(tested[first:],tested[first+1:]))
r0=X.fromstring(gzip.decompress(project.read_bytes()))
for tag in ['VideoClipTrackItem','AudioClipTrackItem','VideoClipTrack','AudioClipTrack','VideoMediaSource','AudioMediaSource']:
    assert [X.tostring(e) for e in root.findall(tag)]==[X.tostring(e) for e in r0.findall(tag)]
def stamp(ticks):
    ms=(int(ticks)//T*1000+30)//60
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
(D/srt.name).write_bytes(('\r\n\r\n'.join(f'{i+1}\r\n{stamp(x[0])} --> {stamp(x[1])}\r\n{t}' for i,(x,t) in enumerate(zip(tested,lines)))+'\r\n').encode('utf-8-sig'))
print('verified',len(lines),last,'delta',last-int(rows[-1][1])//T,'max',max(map(width,lines)))
for i,t in enumerate(lines):
    if '也即门内部' in t or '全局时间唯一性是互斥的' in t or '回到和乐性质' in t: print(i+1,t,int(tested[i][0])//T,int(tested[i][1])//T)
