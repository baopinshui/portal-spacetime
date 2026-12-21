from audit import *
from collections import Counter
import gzip, csv, hashlib
D=1089
P0,P1=144570,159445
Y0,Y1=P0+D,P1+D
A,B=160985,165466
start=40*3600+5*60
disk=w/'disk.prproj'
backup=w/'saved-before.prproj'
stage=w/'stage.prproj'
def check_group(v,o,raw,sub,stop,cut,cutend,srcStart,srcEnd):
    vr,old=sums(raw)
    change=o[sub][0]-old[cut][0]
    assert o[sub:stop]==[(x+change,y+change,z) for x,y,z in old[cut:cutend]]
    nums=[]
    for tr,pre in zip(v,vr):
        expected=[]
        for n,x,y,ip,op,u in pre:
            a,b=max(x,srcStart*T),min(y,srcEnd*T)
            if a>=b:continue
            expected.append((n,a+change*T,b+change*T,ip+a-x,op+b-y,u))
        actual=[e for e in tr if (srcStart+change)*T<=e[1]<(srcEnd+change)*T]
        if actual!=expected:
            for i in range(max(len(actual),len(expected))):
                if actual[i:i+1]!=expected[i:i+1]:
                    print('mismatch',i,actual[i:i+1],expected[i:i+1]);break
        assert expected==actual
        nums.append(len(actual))
    print('source comparison',sub,stop,change,nums)
    return sum(nums)
def confirm(v,o):
    assert len(o)==608 and o[508][1]==144099 and o[509][0]==144373 and o[512][0]==145601
    assert o[569][1]==Y1 and o[572][0]==A and o[586][1]==B and o[-1][1]==171372
    assert write_srt(o)==srt.read_bytes() and visible(Document(src))==[z for x,y,z in o]
    assert check_group(v,o,w.parent/'line-sync-1217-pocket/before-传送门.prproj',509,570,519,580,148387,148387+Y1-145601)==60
    assert check_group(v,o,w.parent/'line-sync-1217-materials/saved-before.prproj',572,587,366,381,102919,107400)==18
    for tr in v:assert all(l[2]<=r[1] for l,r in zip(tr,tr[1:]))
    spans=[];a=start
    for n,x,y,*_ in v[0]:
        if y<=start*T:continue
        if x>a*T:spans.append((a,x//T))
        a=y//T
    spans.append((a,o[-1][1]))
    print('no V1',[(tc(x),tc(y),y-x) for x,y in spans])
    assert spans==[(start,Y0),(Y1,A),(B,171372)]
def report(v,o):
    def when(f):return '00:'+tc(f)
    path=w/'40分05秒至片尾_逐句核对.csv'
    counts=Counter()
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        c=csv.writer(f)
        c.writerow(['字幕序号','开始（60 fps）','结束（不含）','字幕原文','画面核对','缺画面帧数','V1 主画面','V2 叠层','V3 小窗或标记'])
        for i,(x,y,z) in enumerate(o):
            if y<=start:continue
            covered=0;names=[]
            for k,tr in enumerate(v[:3]):
                parts=[]
                for n,a,b,ip,op,u in tr:
                    lo=max(x,a//T);hi=min(y,b//T)
                    if lo>=hi:continue
                    parts.append(f'{tc(lo)}–{tc(hi)}  {n}')
                    if not k:covered+=hi-lo
                names.append('\n'.join(parts))
            gap=y-x-covered
            if not covered:
                stat='旧转场已撤下' if i<512 else '新增过渡句待接画面' if i<572 else '尚无画面'
            elif gap:stat='前 58 帧原属旧标题，其后已对齐'
            elif x<Y1:stat='已后移 1089 帧，与原剪点一致'
            else:stat='与搬动前原剪点一致'
            counts[stat]+=1
            c.writerow([i+1,when(x),when(y),z,stat,gap,*names])
    print('captions from 40:05',sum(counts.values()),dict(counts))
def correct(prev):
    r,v,m,c,t=tree(prev)
    o=captions(prev)
    assert list(map(len,v))==[425,218,50,6,2,3]
    if prev!=disk:assert (v,o)==sums(disk),'Timeline has changed since analysis'
    ids={k.get('ObjectID'):k for k in r if k.get('ObjectID')}
    uid={k.get('ObjectUID'):k for k in r if k.get('ObjectUID')}
    seq,=[e for e in r.findall('Sequence') if e.findtext('Name')=='传送门']
    tracks=[uid[k.get('ObjectURef')] for g in seq.findall('TrackGroups/TrackGroup/Second') for k in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track')]
    nfix=[]
    for tr in tracks:
        assert all(int(ids[q.get('ObjectRef')].findtext('.//End'))<start*T for q in tr.findall('.//TransitionItems/TrackItems/TrackItem'))
        if tr.tag!='VideoClipTrack':continue
        num=0
        for q in tr.findall('.//ClipItems/TrackItems/TrackItem'):
            it=ids[q.get('ObjectRef')].find('.//TrackItem')
            x=int(it.findtext('Start') or '0');y=int(it.findtext('End'))
            if y<=P0*T or x>=P1*T:continue
            assert P0*T<=x<y<=P1*T
            it.find('Start').text=str(x+D*T);it.find('End').text=str(y+D*T)
            num+=1
        nfix.append(num)
    print('moved by track',nfix)
    assert nfix==[46,10,4,0,0,0]
    stage.write_bytes(gzip.compress(X.tostring(r,encoding='UTF-8',xml_declaration=True),mtime=0))
    verify(prev,stage)
def verify(prev,output):
    r,v,m,c,t=tree(prev);b,v2,m2,c2,t2=tree(output)
    assert m==m2 and c==c2 and t==t2 and len(r)==len(b)
    o=captions(output)
    assert o==captions(prev)
    changes=Counter(a.tag for a,d in zip(r,b) if X.tostring(a)!=X.tostring(d))
    print('XML changes',changes)
    assert changes==Counter(VideoClipTrackItem=60)
    for old,new in zip(v,v2):
        want=[(n,x+D*T,y+D*T,ip,op,u) if P0*T<=x<P1*T else (n,x,y,ip,op,u) for n,x,y,ip,op,u in old]
        assert want==new
    confirm(v2,o)
    report(v2,o)
if __name__=='__main__':
    if '--verify' in sys.argv:verify(backup,pr)
    elif '--install' in sys.argv:
        pos=(w/'position.txt').read_text('utf-8-sig').strip()
        (w/'restore.txt').write_text(str(int(pos)),'ascii')
        assert pr.read_bytes()==backup.read_bytes()
        correct(backup)
        assert pr.read_bytes()==backup.read_bytes()
        want=stage.read_bytes()
        os.replace(stage,pr)
        assert pr.read_bytes()==want
        print('installed',pr)
    else:correct(disk)
