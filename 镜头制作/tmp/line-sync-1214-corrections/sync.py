from pathlib import Path
import os,shutil,sys,uuid,zipfile
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import *
assert Path.cwd()==w.parents[1]
ix=[464,473]
assert diffs(caps,lines)==[('replace',i,i+1,i,i+1) for i in ix]
assert len(caps)==len(lines)==530 and not long
assert lines[464]==caps[464].replace('另场景','令场景')
assert lines[473]==caps[473].replace('光自身的测地线线长','零测地线自身的仿射参数')
assert strip_brackets(''.join(old_doc))==''.join(caps)
assert [p.text for p in d.paragraphs]==(w/'live.txt').read_bytes().decode('utf-8-sig').replace('\x0b','\n').split('\r')[:-1]
for f in (full,srt):
    assert f.read_bytes()==(w/('before-'+f.name)).read_bytes()
if '--install' not in sys.argv:
    assert project.read_bytes()==(w/('before-'+project.name)).read_bytes()
    (w/'source-saved.docx').write_bytes(source.read_bytes())
    with ZipFile(full) as src,ZipFile(w/full.name,'w') as dest:
        for part in src.infolist():
            blob=src.read(part)
            if part.filename=='word/document.xml':
                for i in ix:
                    assert blob.count(caps[i].encode())==1
                    blob=blob.replace(caps[i].encode(),lines[i].encode())
            dest.writestr(part,blob)
    raw=srt.read_bytes()
    for i in ix:
        assert raw.count(caps[i].encode())==1
        raw=raw.replace(caps[i].encode(),lines[i].encode())
    (w/srt.name).write_bytes(raw)
assert source.read_bytes()==(w/'source-saved.docx').read_bytes()
assert [v.splitlines()[2] for v in (w/srt.name).read_text('utf-8-sig').strip().split('\n\n')]==lines
assert strip_brackets(''.join(p.text for p in Document(w/full.name).paragraphs))==''.join(lines)
raw=gzip.decompress(project.read_bytes())
root=X.fromstring(raw)
ids={v.get('ObjectID'):v for v in root if v.get('ObjectID')}
refs=root.find('CaptionDataClipTrack').find('.//TrackItems')
assert len(refs)==len(lines)
prior=(w/'before-传送门.prproj')
original=get(prior)
assert [(a,b,dec(base64.b64decode(txt))) for a,b,txt in get(project)]==[(a,b,dec(base64.b64decode(txt))) for a,b,txt in original]
for i in ix:
    item=ids[refs[i].get('ObjectRef')]
    block=ids[item.find('BlockVector/BlockVectorItem').get('ObjectRef')]
    leaf=block.find('FormattedTextData')
    prev=base64.b64decode(leaf.text)
    assert dec(prev)==caps[i]
    a,b=caps[i].encode(),lines[i].encode()
    j=prev.index(a)
    assert prev.count(a)==1 and int.from_bytes(prev[j-4:j],'little')==len(a) and not any(prev[j+len(a):])
    v=bytearray(prev[:j-4]+struct.pack('<I',len(b))+b+b'\0')
    v.extend(b'\0'*(-len(v)%4)); struct.pack_into('<I',v,0,len(v)-12)
    assert dec(v)==lines[i] and v[4:j-4]==prev[4:j-4]
    old=X.tostring(leaf,encoding='UTF-8',with_tail=False)
    leaf.text=base64.b64encode(v).decode('ascii')
    leaf.set('BinaryHash',str(uuid.UUID(hashlib.md5(v).hexdigest()[:24]+f'{len(v)+12:08x}')))
    new=X.tostring(leaf,encoding='UTF-8',with_tail=False)
    assert raw.count(old)==1
    raw=raw.replace(old,new)
stage=w/'staged.prproj'
stage.write_bytes(gzip.compress(raw,mtime=0))
after=get(stage)
assert [(a,b) for a,b,_ in original]==[(a,b) for a,b,_ in after]
assert [dec(base64.b64decode(v)) for a,b,v in after]==lines
assert [i for i,(a,b) in enumerate(zip(get(project),after)) if a!=b]==ix
assert (starts[452],ends[452],ends[-1])==(127610,127966,148609)
print('Verified 530 cues, previous timecodes intact:',[(i+1,starts[i],ends[i],lines[i]) for i in ix])
if '--install' in sys.argv:
    assert project.read_bytes()==(w/'saved-on-close.prproj').read_bytes()
    for src,f in [(stage,project),(w/full.name,full),(w/srt.name,srt)]:
        temp=w/('install-'+f.name)
        shutil.copy2(src,temp)
        os.replace(temp,f)
        assert f.read_bytes()==src.read_bytes()
    print('Installed')

