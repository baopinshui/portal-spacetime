from pathlib import Path
from fractions import Fraction
from zipfile import ZipFile
import hashlib, uuid, shutil, unicodedata, copy
from lxml import etree as X

D = Path('tmp/line-sync-clock-values')
helpers = (D/'read_caps.py').read_text('utf-8-sig')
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
            nodes=paras[12].xpath('./w:r/w:t',namespaces=ns)
            old=''.join(n.text or '' for n in nodes)
            new=groups[11]
            assert old.replace(''.join(caps[193:196]),''.join(lines[194:198]),1)==new
            from bisect import bisect_right
            from itertools import accumulate
            starts=[0]+list(accumulate(len(n.text or '') for n in nodes))
            for op,a0,a1,b0,b1 in reversed(difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes()):
                if op=='equal':continue
                idx=bisect_right(starts,a0)-1
                if a0==a1:
                    n=nodes[idx];x=a0-starts[idx];n.text=n.text[:x]+new[b0:b1]+n.text[x:]
                    continue
                for q in range(bisect_right(starts,a1-1)-1,idx-1,-1):
                    n=nodes[q];x=max(0,a0-starts[q]);y=min(starts[q+1],a1)-starts[q]
                    n.text=n.text[:x]+(new[b0:b1] if q==idx else '')+n.text[y:]
            assert ''.join(n.text or '' for n in nodes)==new
            data=X.tostring(tree,encoding='UTF-8',xml_declaration=True,standalone=True)
        dst.writestr(entry,data)
full_paras=[p.text for p in Document(D/full.name).paragraphs]
assert strip_brackets(''.join(full_paras))==''.join(lines)
assert [i for i,(x,y) in enumerate(zip(full_paras, [p.text for p in Document(full).paragraphs])) if x!=y]==[12]

# The earlier edited sequence deliberately combines these two unchanged source lines.
assert ''.join(lines[133:135])==caps[133]
lines=lines[:133]+[caps[133]]+lines[135:]
# Preserve the independently edited Premiere line before the target passage.
assert '审美来说' in lines[181] and '审美来说' in caps[181]
lines[181]=caps[181]
width=lambda t:sum(.5 if c.isascii() and c.isalpha() else 1 for c in t if unicodedata.category(c)[0] not in 'PZC')
dur=lambda t:Fraction(int(width(t)*2)*150,23)+30
assert max(map(width,lines))<=30
rows=sorted(a,key=lambda t:int(t[0]));T=4233600000
first=next(i for i,(x,y) in enumerate(zip(caps,lines)) if x!=y)
base=int(rows[first][0])//T
assert first==193 and lines[first+4:]==caps[first+3:]
# Recover fractional phase at the existing join from adjacent unchanged subtitle boundaries.
phase=[Fraction(i,46) for i in range(-23,23)]
acc=Fraction(0)
for j in range(first-1,first-21,-1):
    acc+=dur(caps[j])
    candidates=[f for f in phase if int(base+f-acc+Fraction(1,2))==int(rows[j][0])//T]
    if not candidates:break
    phase=candidates
shift=base+int(phase[len(phase)//2]+sum(map(dur,lines[first:first+4]))+Fraction(1,2))-int(rows[first+3][0])//T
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
def nodes(ref):
    item=ids[ref.get('ObjectRef')]
    chain=ids[item.find('.//Components').get('ObjectRef')]
    sub=ids[item.find('.//SubClip').get('ObjectRef')]
    clip=ids[sub.find('Clip').get('ObjectRef')]
    block=ids[item.find('./BlockVector/BlockVectorItem').get('ObjectRef')]
    return item,chain,sub,clip,block
assert len(lines)==len(refs)+1 and used==set(range(len(refs)))
for ref in refs:items.remove(ref)
newid=max(map(int,ids))+1
for k,idx in enumerate(order):
    if idx is None:
        group=copy.deepcopy(nodes(refs[first]))
        mapping={el.get('ObjectID'):str(newid+i) for i,el in enumerate(group)}
        newid+=len(group)
        for el in group:
            el.set('ObjectID',mapping[el.get('ObjectID')]);ids[el.get('ObjectID')]=el
            for child in el.iter():
                if child.get('ObjectRef') in mapping:child.set('ObjectRef',mapping[child.get('ObjectRef')])
                if child.tag=='ClipID':child.text=str(uuid.uuid4())
            root.append(el)
        ref=copy.deepcopy(refs[first]);ref.set('ObjectRef',group[0].get('ObjectID'))
        order[k]=len(refs);refs.append(ref)
    items.append(refs[order[k]])
acc=phase[len(phase)//2];last=base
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
    if i<first+4:
        acc+=dur(lines[i]);end=base+int(acc+Fraction(1,2))
    else:
        oldrow=rows[order[i]]
        assert int(oldrow[0])//T+shift==last
        end=int(oldrow[1])//T+shift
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
    if i in [163,164,165,166,167,168]: print(i+1,t,int(tested[i][0])//T,int(tested[i][1])//T)
