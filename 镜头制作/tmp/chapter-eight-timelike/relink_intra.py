from intra import *
import psutil,shutil
backup=root/'备份'/'传送门_20261216_第八节五条参数逐帧化前.prproj'
def closed():
    assert not any(p.info['name'] and p.info['name'].casefold()=='adobe premiere pro.exe' for p in psutil.process_iter(['name'])),'Premiere running'
def refs(raw):
    tree=ET.fromstring(raw)
    by={x.get('ObjectID',x.get('ObjectUID')):x for x in tree}
    def ref(x,tag):
        if x is not None:
            el=x.find(tag)
            if el is not None:return by[el.get('ObjectRef',el.get('ObjectURef'))]
    clips=[]
    for seq in tree.findall('Sequence'):
        if seq.findtext('Name')!='传送门':continue
        for link in seq.findall('TrackGroups/TrackGroup/Second'):
            for t in by[link.get('ObjectRef')].findall('TrackGroup/Tracks/Track'):
                tr=by[t.get('ObjectURef')]
                if tr.tag!='VideoClipTrack' or int(t.get('Index'))!=1:continue
                for entry in tr.findall('.//ClipItems/TrackItems/TrackItem'):
                    track=by[entry.get('ObjectRef')]
                    a,b=[int(track.findtext('.//TrackItem/'+key,'0'))//4233600000 for key in ['Start','End']]
                    if a not in [x[0] for x in targets]:continue
                    cl=ref(ref(track,'ClipTrackItem/SubClip'),'Clip')
                    m=ref(ref(cl,'Clip/Source'),'MediaSource/Media')
                    assert int(cl.findtext('.//InPoint','0'))==0
                    fp=Path(m.findtext('FilePath'))
                    assert fp.is_file() and fp==Path(m.findtext('ActualMediaFilePath'))==project.parent/m.findtext('RelativePath')
                    clips.append((a,b,fp))
    return sorted(clips)
def patch(raw):
    assert refs(raw)==[(a,b,src) for a,b,src,_ in targets]
    modified=raw
    for a,b,src,dst in targets:
        assert info(dst,b-a)==b-a
        for key in ('RelativePath','FilePath','ActualMediaFilePath'):
            def field(p):
                path=str(p) if key!='RelativePath' else '.\\'+str(p.relative_to(project.parent))
                return ('<'+key+'>'+path+'</'+key+'>').encode()
            assert modified.count(field(src))==1
            modified=modified.replace(field(src),field(dst))
    assert refs(modified)==[(a,b,dst) for a,b,src,dst in targets]
    return modified
def install():
    closed()
    before=project.read_bytes()
    report=json.loads((here/'intra.json').read_text('utf8'))
    assert len(report)==len(targets)==5
    for r,(a,b,src,dst) in zip(report,targets):
        assert r['keys']==b-a and r['path']==str(dst) and r['hashlist']==sha256((here/f'intra-{a}.framemd5').read_bytes()).hexdigest()
    raw=gzip.decompress(before)
    new=patch(raw)
    assert not backup.exists()
    shutil.copy2(project,backup)
    assert backup.read_bytes()==before
    stage=project.with_suffix('.prproj.intra-staging')
    data=gzip.compress(new,compresslevel=6,mtime=0)
    with stage.open('xb') as h:
        h.write(data);h.flush();os.fsync(h.fileno())
    assert gzip.decompress(stage.read_bytes())==new
    assert contents(stage)==contents(backup) and captions(stage)==captions(backup)
    closed()
    assert project.read_bytes()==before
    os.replace(stage,project)
def confirm():
    result=gzip.decompress(project.read_bytes())
    assert result==patch(gzip.decompress(backup.read_bytes()))
    assert captions(backup)==captions(project) and contents(backup)==contents(project)
    print('only 15 media path fields changed;',len(captions(project)),'captions;',sum(contents(project).values()),'sequence items unchanged')
    for a,b,p in refs(result):print('V2',a,b,info(p,b-a),p.name)
    print('backup',backup)
if __name__=='__main__':
    if 'install' in sys.argv: install()
    confirm()
