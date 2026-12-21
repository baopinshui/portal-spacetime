from draft import *
from collections import Counter
def stage(prev,position):
    assert captions(prev)==old and same(source,src)
    root,vs,ms,cs,ot=tree(prev)
    ids={v.get('ObjectID'):v for v in root if v.get('ObjectID')}
    uid={v.get('ObjectUID'):v for v in root if v.get('ObjectUID')}
    seq=next(v for v in root.findall('Sequence') if v.findtext('Name')=='传送门')
    tracks=[uid[k.get('ObjectURef')] for g in seq.findall('TrackGroups/TrackGroup/Second') for k in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track')]
    def ref(x):return ids[x.get('ObjectRef')]
    def clip(it):return ref(ref(it.find('.//SubClip')).find('Clip'))
    def clone(r):
        # A split owns its own motion, filter components and all curves. Share only source media and source markers.
        group=[ref(r)]
        for x in group:
            for z in x.iter():
                if z.get('ObjectRef') and z.tag not in ('Source','Markers'):
                    assert ref(z) not in group
                    group.append(ref(z))
        assert len(group) in (5,8,12)
        group=copy.deepcopy(group)
        begin=max(map(int,ids))+1
        mapid={e.get('ObjectID'):str(begin+i) for i,e in enumerate(group)}
        for e in group:
            e.set('ObjectID',mapid[e.get('ObjectID')]);ids[e.get('ObjectID')]=e
            for node in e.iter():
                if node.get('ObjectRef') in mapid:node.set('ObjectRef',mapid[node.get('ObjectRef')])
                if node.tag=='ClipID':node.text=str(uuid.uuid4())
            n=e.find('.//TrackItem/Node/ID')
            if n is not None:
                nxt=root.find('.//NextID')
                n.text=nxt.text;nxt.text=str(int(nxt.text)+1)
            root.append(e)
        out=copy.deepcopy(r);out.set('ObjectRef',group[0].get('ObjectID'))
        return out
    def items(tr):return tr.findall('.//ClipItems/TrackItems/TrackItem')
    def reset(rows,orig):
        parent=orig[0].getparent()
        for i,r in enumerate(rows):r.set('Index',str(i))
        parent[:]=rows
    def ends(it,a,b):
        it.find('.//TrackItem/Start').text=str(a)
        it.find('.//TrackItem/End').text=str(b)
    tr,=[tr for tr in tracks if tr.tag=='CaptionDataClipTrack']
    cr=items(tr)
    assert len(cr)==len(old)
    rows=[cr[i] if i is not None else clone(cr[381]) for i in order]
    reset(rows,cr)
    for j,r in enumerate(rows):
        if j<365:continue
        it=ref(r);a,b,t=new[j];ends(it,a*T,b*T)
        if j in (570,571):
            cl=clip(it);assert int(cl.findtext('.//InPoint') or 0)==0
            cl.find('.//OutPoint').text=str((b-a)*T)
        if j in (365,570,571):reword(ref(it.find('.//BlockVectorItem')),t)
    assert not root.xpath('./Marker')
    for track in tracks:
        assert all(int(ref(r).findtext('.//End'))<A*T for r in track.findall('.//TransitionItems/TrackItems/TrackItem'))
        if track.tag!='VideoClipTrack':continue
        original=items(track);rows=[]
        for r in original:
            it=ref(r)
            x=int(it.findtext('.//TrackItem/Start') or '0');y=int(it.findtext('.//TrackItem/End'))
            if y<=A*T:
                rows.append(r);continue
            if x<A*T:
                # Keep the left part at the sixth-section seam. Move only the tail to the later passage.
                assert y==103236*T
                right=clone(r);cl=clip(it);cut=int(cl.findtext('.//InPoint') or '0')+A*T-x
                assert int(cl.findtext('.//OutPoint'))-cut==317*T
                ends(it,x,A*T);cl.find('.//OutPoint').text=str(cut);rows.append(r)
                r=right;it=ref(r);x=A*T;clip(it).find('.//InPoint').text=str(cut)
            if x==B*T:
                assert y==108113*T and int(clip(it).findtext('.//InPoint') or '0')==0
                clip(it).find('.//InPoint').text=str((C-B)*T)
                x=C*T
            assert (A*T<=x<y<=B*T or C*T<=x<y<=D*T or D*T<=x<y)
            off=shift(x);ends(it,x+off,y+off);rows.append(r)
        rows.sort(key=lambda r:int(ref(r).findtext('.//TrackItem/Start') or '0'))
        reset(rows,original)
    for sl in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
        if sl.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
            dur=sl.find('OriginalDuration')
            if dur is not None:
                assert int(dur.text)==old[-1][1]*T
                dur.text=str(new[-1][1]*T)
    for key in ['MZ.InPoint','MZ.OutPoint','MZ.WorkInPoint','MZ.WorkOutPoint','Monitor.ProgramZoomOut','TL.SQVisibleBaseTime']:
        el=seq.find('Node/Properties/'+key)
        if el is not None:el.text=str(clock(int(el.text)))
    position=clock(position)
    seq.find('Node/Properties/MZ.EditLine').text=str(position)
    (w/'restore.txt').write_text(str(position),'ascii')
    (w/'stage.prproj').write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
def verify(prev,dest,fullfile,sub):
    assert same(source,src) and captions(dest)==new and sub.read_bytes()==write_srt(new)
    assert clean(''.join(para.text for para in Document(fullfile).paragraphs))==''.join(text)
    a,av,am,ac,at=tree(prev);b,bv,bm,bc,bt=tree(dest)
    assert len(a)+25==len(b) and am==bm and at==bt
    assert len(bc)==608
    for j,i in enumerate(order):
        if j in (570,571):assert bc[j][2:]==[0,(new[j][1]-new[j][0])*T]
        elif j==365:assert bc[j][0]==ac[i][0] and bc[j][2:]==ac[i][2:]
        else:assert ac[i]==bc[j]
    assert list(map(len,av))==[423,217,50,6,2,3] and list(map(len,bv))==[424,218,50,6,2,3]
    count=0
    for oldtrack,newtrack in zip(av,bv):
        expected=[]
        for n,x,y,ip,op,u in oldtrack:
            # Independent intersections based on the four retained timeline intervals.
            for start,end,offset in [(0,A,0),(A,B,target-A),(C,D,A-C),(D,old[-1][1],delta)]:
                lo=max(x,start*T);hi=min(y,end*T)
                if hi<=lo:continue
                expected.append((n,lo+offset*T,hi+offset*T,ip+lo-x,op-(y-hi),u))
                if start==A:count+=1
        assert sorted(expected,key=lambda z:z[1])==newtrack
        assert all(l[2]<=r[1] for l,r in zip(newtrack,newtrack[1:]))
        assert not any(x<target*T and y>intro*T for _,x,y,*_ in newtrack)
    assert count==18
    touched=Counter(x.tag for x,y in zip(a,b) if X.tostring(x)!=X.tostring(y))
    print('changes',touched)
    assert set(touched)<={'Project','CaptionDataClipTrack','CaptionDataClipTrackItem','Sequence','VideoSequenceSource','AudioSequenceSource','VideoClipTrack','VideoClipTrackItem','VideoClip','TranscriptClip','Block'}
    assert len({v.get('ObjectID') for v in b if v.get('ObjectID')})==len([v for v in b if v.get('ObjectID')])
    print('verified',count,'transplanted items,',len(bc),'subtitles,',len(am),'media and',sum(map(len,bv)),'video items on main sequence',tc(new[-1][1]))
