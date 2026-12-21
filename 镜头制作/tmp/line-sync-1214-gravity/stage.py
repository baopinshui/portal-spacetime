from pathlib import Path
import sys,os,shutil,uuid,zipfile
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import *
assert Path.cwd()==w.parents[1]
for f in (source,full,srt):
    assert f.read_bytes()==(w/('before-'+f.name)).read_bytes(),f
assert not long and len(lines)==530 and len(caps)==509
assert diffs(caps,lines)==[('replace',452,453,452,453),('replace',455,456,455,477)]
assert strip_brackets(''.join(old_doc))==''.join(caps)
assert starts[452]==127610 and ends[452]==127966 and starts[455]==128470
assert all(ends[i]==starts[i+1] for i in range(452,len(caps)-1))
if '--after-close' not in sys.argv:
    assert project.read_bytes()==(w/('before-'+project.name)).read_bytes()
    # Only two text leaves change. Preserve paragraph, run and section properties.
    with ZipFile(full) as src, ZipFile(w/full.name,'w') as dest:
        doc=X.fromstring(src.read('word/document.xml'))
        para=doc.find(qn('w:body')).findall(qn('w:p'))[19]
        runs=para.findall(qn('w:r'))
        for idx,j,txt in [(3,452,lines[452]),(4,455,''.join(lines[455:477]))]:
            leaf=runs[idx].find(qn('w:t'))
            assert leaf.text.count(caps[j])==1
            leaf.text=leaf.text.replace(caps[j],txt)
        for info in src.infolist():
            data=X.tostring(doc,encoding='UTF-8',xml_declaration=True,standalone=True) if info.filename=='word/document.xml' else src.read(info)
            dest.writestr(info,data)
dnew=[p.text for p in Document(w/full.name).paragraphs]
assert dnew[:19]==old_doc[:19] and dnew[20:]==old_doc[20:]
assert dnew[19]==groups[18] and strip_brackets(''.join(dnew))==''.join(lines)
root=X.fromstring(gzip.decompress(project.read_bytes()))
ids={v.get('ObjectID'):v for v in root if v.get('ObjectID')}
uid={v.get('ObjectUID'):v for v in root if v.get('ObjectUID')}
seq=next(v for v in root.findall('Sequence') if v.findtext('Name')=='传送门')
tracks=[uid[k.get('ObjectURef')] for g in seq.findall('TrackGroups/TrackGroup/Second') for k in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track')]
def content_end(track):
    return max((int(ids[ref.get('ObjectRef')].findtext('.//End'))//T for ref in track.findall('.//TrackItems/TrackItem')),default=0)
assert max(content_end(tr) for tr in tracks if tr.tag!='CaptionDataClipTrack')==starts[455]
tr,=[tr for tr in tracks if tr.tag=='CaptionDataClipTrack']
items=tr.find('.//TrackItems')
refs=list(items)
def nodes(ref):
    it=ids[ref.get('ObjectRef')]
    sub=ids[it.find('.//SubClip').get('ObjectRef')]
    return it,ids[it.find('.//Components').get('ObjectRef')],sub,ids[sub.find('Clip').get('ObjectRef')],ids[it.find('BlockVector/BlockVectorItem').get('ObjectRef')]
def clone(ref):
    group=copy.deepcopy(nodes(ref)); nxt=max(map(int,ids))+1
    remap={n.get('ObjectID'):str(nxt+i) for i,n in enumerate(group)}
    for n in group:
        n.set('ObjectID',remap[n.get('ObjectID')]);ids[n.get('ObjectID')]=n
        for sub in n.iter():
            if sub.get('ObjectRef') in remap:sub.set('ObjectRef',remap[sub.get('ObjectRef')])
            if sub.tag=='ClipID':sub.text=str(uuid.uuid4())
        root.append(n)
    new=copy.deepcopy(ref);new.set('ObjectRef',group[0].get('ObjectID'))
    return new
assert len(refs)==509 and [int(nodes(r)[0].findtext('.//Start') or 0)//T for r in refs]==starts
target=refs[:456]+[clone(refs[455]) for _ in range(21)]+refs[456:]
items[:]=target
def reword(block,value):
    b=block.find('FormattedTextData');s=base64.b64decode(b.text)
    old=dec(s).encode('utf8');raw=value.encode('utf8')
    i=s.index(old)
    assert s.count(old)==1 and int.from_bytes(s[i-4:i],'little')==len(old) and not any(s[i+len(old):])
    data=bytearray(s[:i-4]+struct.pack('<I',len(raw))+raw+b'\0')
    data.extend(b'\0'*(-len(data)%4));struct.pack_into('<I',data,0,len(data)-12)
    assert dec(data)==value and s[4:i-4]==data[4:i-4]
    b.text=base64.b64encode(data).decode('ascii')
    b.set('BinaryHash',str(uuid.UUID(hashlib.md5(data).hexdigest()[:24]+f'{len(data)+12:08x}')))
timing=list(zip(starts[:455],ends[:455]))
p=Fraction(0)
for txt in lines[455:477]:
    p+=Fraction(int(width(txt)*2)*150,23)+30
    timing.append((timing[-1][1],starts[455]+floor(p+Fraction(1,2))))
shift=timing[-1][1]-starts[456]
timing.extend((a+shift,b+shift) for a,b in zip(starts[456:],ends[456:]))
assert len(timing)==len(target)==len(lines)
for j,(ref,text,(a,b)) in enumerate(zip(target,lines,timing)):
    if j<455 and j!=452:continue
    it,_,_,clip,block=nodes(ref)
    if j==452 or j<477:reword(block,text)
    if j==452:continue
    ref.set('Index',str(j))
    it.find('.//Start').text=str(a*T);it.find('.//End').text=str(b*T)
    if j<477:
        assert clip.findtext('.//InPoint')=='0'
        clip.find('.//OutPoint').text=str((b-a)*T)
end=timing[-1][1]
for n in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
    if n.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
        dur=n.find('OriginalDuration')
        if dur is not None and int(dur.text)<end*T:dur.text=str(end*T)
zoom=seq.find('Node/Properties/Monitor.ProgramZoomOut')
if zoom is not None and zoom.text==str(ends[-1]*T):zoom.text=str(end*T)
stage=w/'staged.prproj'
stage.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
want=[(a,b,t) for (a,b),t in zip(timing,lines)]
assert [(int(a)//T,int(b)//T,dec(base64.b64decode(v))) for a,b,v in get(stage)]==want
def stamp(f):
    ms=(f*1000+30)//60
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
(w/srt.name).write_bytes(('\r\n\r\n'.join(f'{i+1}\r\n{stamp(a)} --> {stamp(b)}\r\n{t}' for i,(a,b,t) in enumerate(want))+'\r\n').encode('utf-8-sig'))
(w/'cues.json').write_text(json.dumps(want,ensure_ascii=False,indent=1),'utf8')
(w/'stagebase.sha256').write_text(hashlib.sha256(project.read_bytes()).hexdigest())
print('Stage verified',len(want),want[452],want[455],want[476],want[-1],'shift',shift,'max',max(map(width,lines)))

