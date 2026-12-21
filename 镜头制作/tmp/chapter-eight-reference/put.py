from draft import *
def stage(prev,position):
    assert captions(prev)==old and same(source,src)
    root,vs,ms,cs,ot=tree(prev)
    ids={v.get('ObjectID'):v for v in root if v.get('ObjectID')}
    uid={v.get('ObjectUID'):v for v in root if v.get('ObjectUID')}
    seq=next(v for v in root.findall('Sequence') if v.findtext('Name')=='传送门')
    tracks=[uid[k.get('ObjectURef')] for g in seq.findall('TrackGroups/TrackGroup/Second') for k in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track')]
    def ref(x):return ids[x.get('ObjectRef')]
    def parts(r):
        it=ref(r);sub=ref(it.find('.//SubClip'))
        return it,ref(it.find('.//Components')),sub,ref(sub.find('Clip')),ref(it.find('.//BlockVectorItem'))
    def newcaption(r):
        group=copy.deepcopy(parts(r))
        begin=max(map(int,ids))+1
        mapid={e.get('ObjectID'):str(begin+i) for i,e in enumerate(group)}
        for e in group:
            e.set('ObjectID',mapid[e.get('ObjectID')]);ids[e.get('ObjectID')]=e
            for node in e.iter():
                if node.get('ObjectRef') in mapid:node.set('ObjectRef',mapid[node.get('ObjectRef')])
                if node.tag=='ClipID':node.text=str(uuid.uuid4())
            root.append(e)
        out=copy.deepcopy(r);out.set('ObjectRef',group[0].get('ObjectID'))
        return out
    tr,=[tr for tr in tracks if tr.tag=='CaptionDataClipTrack']
    cr=tr.findall('.//ClipItems/TrackItems/TrackItem')
    assert len(cr)==len(old)
    items=cr[:I]+[newcaption(cr[I-1])]+cr[I:]
    cr[0].getparent()[:]=items
    for i,r in enumerate(items):
        if i<I:continue
        r.set('Index',str(i))
        it,_,_,cl,block=parts(r);a,b,t=new[i]
        it.find('.//TrackItem/Start').text=str(a*T)
        it.find('.//TrackItem/End').text=str(b*T)
        if i==I:
            assert int(cl.findtext('.//InPoint') or 0)==0
            cl.find('.//OutPoint').text=str((b-a)*T)
            reword(block,t)
    assert not root.xpath('./Marker')
    def moved(t):return t+delta*T if t>=at*T else t
    for track in tracks:
        if track.tag=='VideoClipTrack':
            for r in track.findall('.//ClipItems/TrackItems/TrackItem'):
                it=ref(r).find('.//TrackItem')
                if int(it.findtext('End'))<=at*T:continue
                assert int(it.findtext('Start'))>=at*T
                for p in ['Start','End']:
                    node=it.find(p);node.text=str(moved(int(node.text)))
        assert all(int(ref(r).findtext('.//End'))<at*T for r in track.findall('.//TransitionItems/TrackItems/TrackItem'))
    for sl in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
        if sl.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
            dur=sl.find('OriginalDuration')
            if dur is not None:
                assert int(dur.text)==old[-1][1]*T
                dur.text=str(new[-1][1]*T)
    for key in ['MZ.InPoint','MZ.OutPoint','MZ.WorkInPoint','MZ.WorkOutPoint','Monitor.ProgramZoomOut','TL.SQVisibleBaseTime']:
        el=seq.find('Node/Properties/'+key)
        if el is not None:el.text=str(moved(int(el.text)))
    position=moved(position)
    seq.find('Node/Properties/MZ.EditLine').text=str(position)
    (w/'restore.txt').write_text(str(position),'ascii')
    (w/'stage.prproj').write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
def verify(prev,dest,fullfile,sub):
    assert same(source,src) and [t for a,b,t in captions(dest)]==text
    assert captions(dest)==new and sub.read_bytes()==write_srt(new)
    assert clean(''.join(para.text for para in Document(fullfile).paragraphs))==''.join(text)
    a,av,am,ac,at=tree(prev);b,bv,bm,bc,bt=tree(dest)
    assert len(a)+5==len(b) and am==bm and at==bt
    assert len(bc)==607 and ac==bc[:I]+bc[I+1:]
    assert bc[I][2:]==[0,delta*T]
    assert list(map(len,av))==[406,205,50,6,2,3]
    shifted=[[ (name,x+d,y+d,ip,op,uid) for name,x,y,ip,op,uid in tr for d in [delta*T if x>=old[I][0]*T else 0]] for tr in av]
    assert shifted==bv
    assert all(hi<=lo2 for tr in bv for (_,lo,hi,*_),(_,lo2,hi2,*_) in zip(tr,tr[1:]))
    j=old[I][0]
    expected=json.loads((w.parent/'chapter-eight-zero-pair/plan.json').read_text('utf8'))
    for v,tr in enumerate(bv):
        assert not any(x<(j+delta)*T and y>j*T for _,x,y,*_ in tr)
        if v>1:continue
        assert [(nm,x//T,y//T,ip//T,op//T) for nm,x,y,ip,op,_ in tr if y==j*T or x==(j+delta)*T]==[(Path(q[v+2]).name,q[0]+k*delta,q[1]+k*delta,0,q[1]-q[0]) for k,q in enumerate(expected[:2])]
    print('identical old caption data, in/out, transitions and media;',sum(x>=j*T for tr in av for _,x,*_ in tr),'clips shifted')
    tags={'CaptionDataClipTrack','Sequence','VideoSequenceSource','AudioSequenceSource'}
    changed=set()
    for x,y in zip(a,b):
        if X.tostring(x)!=X.tostring(y):changed.add(x.tag)
    print('modified object types',sorted(changed))
    assert changed<=tags|{'CaptionDataClipTrackItem','TranscriptClip','Block','VideoClipTrackItem'}
    print('matched',len(new),'captions',list(map(len,av)),'unchanged clips per video track',len(at),'transitions',len(am),'media')
def run(commit):
    prev=before(pr)
    pos=141251*T
    if commit:
        assert (w/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
        prev=w/'saved-before.prproj'
        assert not prev.exists()
        shutil.copy2(pr,prev)
        pos=int((w/'position.txt').read_text('utf-8-sig'))
    assert same(full,before(full)) and same(srt,before(srt))
    stage(prev,pos)
    verify(prev,w/'stage.prproj',w/full.name,w/srt.name)
    if not commit:return
    done=[]
    try:
        for target,staged,prior in [(full,w/full.name,before(full)),(srt,w/srt.name,before(srt)),(pr,w/'stage.prproj',prev)]:
            out=w/('put-'+target.name);shutil.copy2(staged,out)
            assert same(src,source) and same(target,prior)
            os.replace(out,target)
            done.append((target,prior))
        verify(prev,pr,full,srt)
    except BaseException:
        for f,prior in reversed(done):shutil.copy2(prior,f)
        raise
    print('Installed main project and scripts',pos//T)
if __name__=='__main__':run('--install' in sys.argv)
