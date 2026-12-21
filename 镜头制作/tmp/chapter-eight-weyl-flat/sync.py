from pathlib import Path
import os,sys,struct,gzip,uuid,base64,shutil,hashlib,json,zipfile
from lxml import etree as X
from collections import Counter
w=Path(__file__).resolve().parent
rootdir=w.parents[1];os.chdir(rootdir)
sys.path.insert(0,'tmp/chapter-six-intuition')
from captions import dec,captions
project=Path('剪辑/传送门.prproj');srt=Path('剪辑/传送门_字幕.srt');whole=Path('讲稿.docx');lines=Path('讲稿_一行一屏.docx')
T=4233600000
old=captions(project)
def srtbytes(seq):
 def stamp(f):
  ms=(f*1000+30)//60
  return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
 return ('\r\n\r\n'.join(f'{i+1}\r\n{stamp(a)} --> {stamp(b)}\r\n{t}' for i,(a,b,t) in enumerate(seq))+'\r\n').encode('utf-8-sig')
root=X.fromstring(gzip.decompress(project.read_bytes()))
ids={v.get('ObjectID'):v for v in root if v.get('ObjectID')}
uid={v.get('ObjectUID'):v for v in root if v.get('ObjectUID')}
seq=next(v for v in root.findall('Sequence') if v.findtext('Name')=='传送门')
tracks=[uid[k.get('ObjectURef')] for g in seq.findall('TrackGroups/TrackGroup/Second') for k in ids[g.get('ObjectRef')].findall('TrackGroup/Tracks/Track')]
def item(r):return ids[r.get('ObjectRef')]
def ir(t):return t.findall('.//ClipItems/TrackItems/TrackItem')
def frames(it):return (int(it.findtext('.//Start') or 0)//T, int(it.findtext('.//End'))//T)
def subclip(it):return item(it.find('.//SubClip'))
def clip(it):return item(subclip(it).find('Clip'))
def name(it):return subclip(it).findtext('Name')
vts=[t for t in tracks if t.tag=='VideoClipTrack']
ct,=[t for t in tracks if t.tag=='CaptionDataClipTrack']
cr=ir(ct)

def reword(block,value):
 b=block.find('FormattedTextData');s=base64.b64decode(b.text)
 before=dec(s).encode('utf8');raw=value.encode('utf8')
 if before==raw:return
 i=s.index(before)
 assert s.count(before)==1 and int.from_bytes(s[i-4:i],'little')==len(before) and not any(s[i+len(before):])
 data=bytearray(s[:i-4]+struct.pack('<I',len(raw))+raw+b'\0')
 data.extend(b'\0'*(-len(data)%4));struct.pack_into('<I',data,0,len(data)-12)
 assert dec(data)==value and s[4:i-4]==data[4:i-4]
 b.text=base64.b64encode(data).decode('ascii')
 b.set('BinaryHash',str(uuid.UUID(hashlib.md5(data).hexdigest()[:24]+f'{len(data)+12:08x}')))
def timeitem(it,a,b):
 if frames(it)==(a,b):return
 ti=it.find('.//TrackItem')
 ti.find('Start').text=str(a*T);ti.find('End').text=str(b*T)
def paras(path):
    x=X.fromstring(zipfile.ZipFile(path).read('word/document.xml'))
    return [''.join(v.text or '' for v in p.findall('.//{*}t')) for p in x.findall('.//{*}p')]
def stage():
    import unicodedata
    from fractions import Fraction
    def width(x):
        return sum(.5 if c.isascii() and c.isalpha() else 1 for c in x if unicodedata.category(c)[0] not in 'PCZ')
    tx=paras(lines)[491:493]
    assert list(map(width,tx))==[24,27] and len(old)==len(cr)==599
    assert old[473][0]==133592 and old[474][1]==134252 and old[-1][1]==168438
    assert all(t.splitlines()[-1]==row[2] for t,row in zip(srt.read_text('utf-8-sig').split('\n\n'),old))
    want=old[:473]
    prior=''.join(t for _,_,t in old[473:475])
    now=''.join(tx)
    clock=sum(Fraction(int(width(t)*2)*150,23)+30 for _,_,t in old[434:473])
    for i,t in enumerate(tx):
        new=clock+Fraction(int(width(t)*2)*150,23)+30
        a=want[-1][1]; b=a+round(new)-round(clock)
        want.append((a,b,t));clock=new
    print(want[-2:])
    assert want[-1][1]==134317
    delta=65
    want.extend((a+delta,b+delta,t) for a,b,t in old[475:])
    for i,(r,(a,b,t)) in enumerate(zip(cr,want)):
        it=item(r)
        assert frames(it)==old[i][:2]
        if i<473:continue
        timeitem(it,a,b)
        if i<=474:
            cl=clip(it)
            assert cl.findtext('.//InPoint')=='0' and int(cl.findtext('.//OutPoint'))==330*T
            cl.find('.//OutPoint').text=str((b-a)*T)
            reword(item(it.find('.//BlockVectorItem')),t)
    moved=[]
    for tr in tracks:
        if tr==ct:continue
        for r in tr.findall('.//TrackItems/TrackItem'):
            it=item(r);a,b=frames(it)
            if b<=133592:continue
            assert a>=147657 and all(int(it.findtext('.//'+tag))%T==0 for tag in ('Start','End'))
            timeitem(it,a+delta,b+delta);moved.append([it.get('ObjectID'),a,b])
    assert len(moved)==60
    for x in root.xpath('./AudioSequenceSource|./VideoSequenceSource'):
        if x.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
            d=x.find('OriginalDuration')
            if d is not None:d.text=str(max(int(d.text),want[-1][1]*T))
    for prop in ('MZ.OutPoint','Monitor.ProgramZoomOut'):
        n=seq.find('Node/Properties/'+prop)
        if n is not None and int(n.text)>134252*T:n.text=str(int(n.text)+T*delta)
    p=w/'stage.prproj'
    p.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),compresslevel=4,mtime=0))
    assert captions(p)==want
    (w/'stage.srt').write_bytes(srtbytes(want))
    (w/'want.json').write_text(json.dumps(want,ensure_ascii=False),'utf8')
    (w/'moved.json').write_text(json.dumps(moved),'utf8')
    with zipfile.ZipFile(whole) as src,zipfile.ZipFile(w/'stage.docx','w') as dst:
        for info in src.infolist():
            d=src.read(info)
            if info.filename=='word/document.xml':
                assert d.count(prior.encode())==1
                d=d.replace(prior.encode(),now.encode())
            dst.writestr(info,d)
    assert paras(w/'stage.docx')==[x.replace(prior,now) for x in paras(whole)]
    print('checked',len(moved),len(want),want[-1])
    if '--put' in sys.argv:
        assert (w/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
        assert captions(project)==old
        pairs=[(whole,'stage.docx'),(srt,'stage.srt'),(project,'stage.prproj')]
        for dest,src in pairs:
            backup=w/('initial-'+dest.name)
            assert not backup.exists()
            shutil.copy2(dest,backup)
            assert backup.read_bytes()==dest.read_bytes()
        for dest,src in pairs:os.replace(w/src,dest)
        print('installed')
if __name__=='__main__':stage()

