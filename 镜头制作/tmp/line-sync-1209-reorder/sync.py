from pathlib import Path
import sys
import uuid
import os
import shutil
import zipfile

w = Path(__file__).resolve().parent
sys.path.insert(0, str(w.parent/'line-sync-1204'))
from examine import *

assert diffs(caps, lines) == [('replace',434,435,434,438),('replace',452,455,455,456)]
assert caps[452:455] == lines[434:437] and not long
for file in (source, full, project):
    assert file.read_bytes() == (w/('before-'+file.name)).read_bytes()

# Move the paragraph boundary to the author's blank line. Carry the original
# XML runs for the moved passage, including formatting within the gravity example.
def replace_word():
    with zipfile.ZipFile(full) as src, zipfile.ZipFile(w/full.name, 'w') as dest:
        xml = X.fromstring(src.read('word/document.xml'))
        ns = {'w': qn('w:p').split('}')[0][1:]}
        first, second = xml.xpath('./w:body/w:p',namespaces=ns)[18:20]
        oldruns = first.findall(qn('w:r'))
        front = second.findall(qn('w:r'))[0]
        def textnode(run):
            leaves = run.findall(qn('w:t'))
            assert len(leaves)==1
            return leaves[0]
        def split(run, left, right):
            follow = copy.deepcopy(run)
            for r,t in ((run,left),(follow,right)):
                node=textnode(r); node.text=t
                if t!=t.strip():node.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
            return follow
        old = textnode(oldruns[13]).text
        left,tail = old.split(caps[434])
        opening = split(oldruns[13],left,lines[437]+tail)
        moved = ''.join(caps[452:455])
        body = textnode(front).text
        assert body.startswith(moved)
        remaining = split(front,moved,lines[455]+body[len(moved):])
        j=second.index(front)+1
        for run in [opening,*oldruns[14:],remaining]:
            second.insert(j,run);j+=1
        for part in src.infolist():
            blob=X.tostring(xml,encoding='UTF-8',xml_declaration=True,standalone=True) if part.filename=='word/document.xml' else src.read(part)
            dest.writestr(part,blob)
    now=[p.text for p in Document(w/full.name).paragraphs]
    assert now[:18]==old_doc[:18] and now[20:]==old_doc[20:]
    assert strip_brackets(now[18])==groups[17] and strip_brackets(now[19])==groups[18]
    assert strip_brackets(''.join(now))==''.join(lines)

replace_word()
root=X.fromstring(gzip.decompress(project.read_bytes()))
ids={n.get('ObjectID'):n for n in root if n.get('ObjectID')}
uids={n.get('ObjectUID'):n for n in root if n.get('ObjectUID')}
seq=next(n for n in root.findall('Sequence') if n.findtext('Name')=='传送门')
items=root.find('CaptionDataClipTrack').find('.//TrackItems')
refs=list(items)
def nodes(ref):
    item=ids[ref.get('ObjectRef')]
    sub=ids[item.find('.//SubClip').get('ObjectRef')]
    return item,ids[item.find('.//Components').get('ObjectRef')],sub,ids[sub.find('Clip').get('ObjectRef')],ids[item.find('BlockVector/BlockVectorItem').get('ObjectRef')]
def duplicate(ref):
    group=copy.deepcopy(nodes(ref)); first=max(map(int,ids))+1
    lookup={n.get('ObjectID'):str(first+i) for i,n in enumerate(group)}
    for n in group:
        n.set('ObjectID',lookup[n.get('ObjectID')]);ids[n.get('ObjectID')]=n
        for v in n.iter():
            if v.get('ObjectRef') in lookup:v.set('ObjectRef',lookup[v.get('ObjectRef')])
            if v.tag=='ClipID':v.text=str(uuid.uuid4())
        root.append(n)
    new=copy.deepcopy(ref);new.set('ObjectRef',group[0].get('ObjectID'))
    return new

assert [int(nodes(r)[0].findtext('.//Start') or 0)//T for r in refs]==starts
order=[*range(434),452,453,454,*range(434,452),None,*range(455,len(refs))]
target=[duplicate(refs[434]) if i is None else refs[i] for i in order]
assert len(order)==len(lines)==len(refs)+1
items[:]=target
timing=[]
for j,(old,ref,txt) in enumerate(zip(order,target,lines)):
    item,_,_,clip,block=nodes(ref)
    ref.set('Index',str(j))
    if j<434:timing.append((starts[j],ends[j]));continue
    start=timing[-1][1]
    blob=block.find('FormattedTextData'); raw=base64.b64decode(blob.text);prior=dec(raw)
    if txt==prior:
        duration=ends[old]-starts[old]
    else:
        assert j in (437,455)
        duration=floor(Fraction(int(width(txt)*2)*150,23)+30+Fraction(1,2))
        needle=prior.encode(); val=txt.encode();p=raw.index(needle)
        assert raw.count(needle)==1 and int.from_bytes(raw[p-4:p],'little')==len(needle) and not any(raw[p+len(needle):])
        content=bytearray(raw[:p-4]+struct.pack('<I',len(val))+val+b'\0'); content.extend(b'\0'*(-len(content)%4))
        struct.pack_into('<I',content,0,len(content)-12)
        blob.text=base64.b64encode(content).decode()
        blob.set('BinaryHash',str(uuid.UUID(hashlib.md5(content).hexdigest()[:24]+f'{len(content)+12:08x}')))
    end=start+duration;timing.append((start,end))
    item.find('.//Start').text=str(start*T);item.find('.//End').text=str(end*T)
    assert clip.findtext('.//InPoint')=='0';clip.find('.//OutPoint').text=str(duration*T)

# Shift every picture layer with its cue. Both layers ending on the shortened
# opening lose the same tail. Preserve the original in points and playback rates.
shift_open=timing[437][0]-starts[434]
shift_gravity=timing[438][0]-starts[435]
seqend=timing[-1][1]
reports=[]
for g in seq.findall('TrackGroups/TrackGroup/Second'):
    for k in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
        track=uids[k.get('ObjectURef')]
        if track.tag!='VideoClipTrack':continue
        prev=0
        for ref in track.findall('.//ClipItems/TrackItems/TrackItem'):
            item=ids[ref.get('ObjectRef')]; ti=item.find('.//TrackItem')
            a=int(ti.findtext('Start') or 0)//T; b=int(ti.findtext('End'))//T
            if b<=starts[434]:continue
            assert starts[434]<=a<b<=starts[452],(a,b)
            delta=shift_open if a<starts[435] else shift_gravity
            x=a+delta;y=b+(shift_gravity if b>=starts[435] else delta)
            assert x>=prev and y>x;prev=y
            sub=ids[item.find('.//SubClip').get('ObjectRef')];cl=ids[sub.find('Clip').get('ObjectRef')]
            trim=b-a-(y-x)
            if trim:
                assert trim==39 and b==starts[435]
                assert len(root.xpath('.//*[@ObjectRef=$ref]',ref=cl.get('ObjectID')))==1
                out=cl.find('.//OutPoint')
                assert int(out.text)-int(cl.findtext('.//InPoint') or 0)==(b-a)*T
                out.text=str(int(out.text)-trim*T)
            ti.find('Start').text=str(x*T);ti.find('End').text=str(y*T)
            reports.append(dict(track=int(k.get('Index'))+1,id=item.get('ObjectID'),name=sub.findtext('Name'),a=a,b=b,x=x,y=y,trim=trim))
        assert not any(int(ids[r.get('ObjectRef')].findtext('.//End') or 0)>starts[434]*T for r in track.findall('.//TransitionItems/TrackItems/TrackItem'))
for n in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
    if n.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
        dur=n.find('OriginalDuration')
        if dur is not None and (int(dur.text)==ends[-1]*T or int(dur.text)<seqend*T):dur.text=str(seqend*T)
for tag in ('Monitor.ProgramZoomOut','MZ.OutPoint','MZ.WorkOutPoint'):
    n=seq.find('./Node/Properties/'+tag)
    if n is not None and n.text==str(ends[-1]*T):n.text=str(seqend*T)
stage=w/'staged.prproj'
stage.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
want=[(a,b,t) for (a,b),t in zip(timing,lines)]
assert [(int(a)//T,int(b)//T,dec(base64.b64decode(v))) for a,b,v in get(stage)]==want
assert shift_open==898 and shift_gravity==859 and seqend-ends[-1]==30
assert len(reports)==19 and sum(r['trim']>0 for r in reports)==2
(w/'sync.json').write_text(json.dumps(dict(cues=want,video=reports,gravityShift=shift_gravity),ensure_ascii=False,indent=1),'utf8')
print('Verified',len(want),'cues,',len(reports),'video clips;',shift_open,shift_gravity,seqend)
