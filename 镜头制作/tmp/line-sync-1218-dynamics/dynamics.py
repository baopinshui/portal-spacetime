from pathlib import Path
import sys,os,shutil,json,difflib,gzip,zipfile
from fractions import Fraction
from lxml import etree as X
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'line-sync-1217-self'))
from sync import src,full,pr,srt,tree,visible,clean,captions,reword,write_srt,T,tc,width,Document
def before(p):return w/('before-'+p.name)
def same(a,b):return a.read_bytes()==b.read_bytes()
for f in (src,full,pr,srt):
    if not before(f).exists():shutil.copy2(f,before(f))
assert same(src,before(src))
orig=captions(before(pr)); text=visible(Document(before(src)))
assert len(orig)==608 and len(text)==602
order=[*range(588),*range(594,608)]
assert [i for i,j in enumerate(order) if orig[j][2]!=text[i]]==[587,589]
assert [j for j,z in enumerate(text) if width(z)>30]==[460]
assert orig[587][0]==165192 and orig[-1][1]==171098
start=orig[587][0]
ends=[start+round(sum(Fraction(round(width(t)*2)*150,23)+30 for t in text[587:i])) for i in range(587,591)]
delta=ends[-1]-orig[596][0]
new=orig[:587]+[(ends[i],ends[i+1],text[587+i]) for i in range(3)]+[(a+delta,b+delta,t) for a,b,t in orig[596:]]
assert all(a[1]==b[0] for a,b in zip(new[586:],new[587:])) and [e[2] for e in new]==text
def word():
    d=Document(before(full));paras=[p.text for p in d.paragraphs]
    assert clean(''.join(paras))==''.join(x[2] for x in orig)
    assert paras[22]==''.join(t for a,b,t in orig[587:599]) and len(d.paragraphs[22].runs)==1
    paras[22]=''.join(text[587:593])
    t,=d.paragraphs[22].runs[0]._r.xpath('./w:t')
    t.text=paras[22]
    with zipfile.ZipFile(before(full)) as source, zipfile.ZipFile(w/full.name,'w') as out:
        for z in source.infolist():
            data=source.read(z)
            if z.filename=='word/document.xml':
                data=X.tostring(d._element,encoding='UTF-8',xml_declaration=True,standalone=True)
            out.writestr(z,data)
    assert [p.text for p in Document(w/full.name).paragraphs]==paras
    (w/srt.name).write_bytes(write_srt(new))
    (w/'cues.json').write_text(json.dumps(new,ensure_ascii=False,indent=1),'utf8')
def remap(t):
    if t<start*T:return t
    if t>=orig[596][0]*T:return t+delta*T
    for j,i in enumerate([587,594,595]):
        a,b,_=orig[i]
        if t<a*T:return ends[j]*T
        if t<b*T:return ends[j]*T+round(Fraction((t-a*T)*(ends[j+1]-ends[j]),(b-a)*T))*T
    raise AssertionError
def stage(prev,position):
    assert captions(prev)==orig and same(src,before(src))
    r,v,m,c,t=tree(prev)
    assert max(y for track in v for _,x,y,*_ in track)==start*T
    ids={x.get('ObjectID'):x for x in r if x.get('ObjectID')}
    seq=next(x for x in r.findall('Sequence') if x.findtext('Name')=='传送门')
    tr,=r.findall('CaptionDataClipTrack'); refs=tr.findall('.//ClipItems/TrackItems/TrackItem')
    assert len(refs)==608 and [x.get('ObjectRef') for x in refs]==[z[0] for z in c]
    def ref(x):return ids[x.get('ObjectRef')]
    def group(x):
        it=ref(x); sub=ref(it.find('.//SubClip')); cl=ref(sub.find('Clip'));bl=ref(it.find('.//BlockVectorItem'))
        return it,sub,cl,bl,ref(it.find('.//Components'))
    removed=[n for x in refs[588:594] for n in group(x)]
    gone={n.get('ObjectID') for n in removed}
    assert len(gone)==30
    refs[0].getparent()[:]=[refs[i] for i in order]
    for z in removed:r.remove(z)
    # ProjectViewState.List stores a separate serialized column table with its own IDs.
    assert not [(el.tag,n.tag) for el in r if el.tag!='Project' for n in el.iter() if n.get('ObjectRef') in gone]
    for i,j in enumerate(order):
        if i<587:continue
        x=refs[j];x.set('Index',str(i))
        it,sub,cl,bl,_=group(x)
        a,b,z=new[i]
        it.find('.//TrackItem/Start').text=str(a*T);it.find('.//TrackItem/End').text=str(b*T)
        if i<590:
            assert int(cl.findtext('.//InPoint') or 0)==0
            cl.find('.//OutPoint').text=str((b-a)*T)
        if i in [587,589]:reword(bl,z)
    for x in r.xpath('./AudioSequenceSource|./VideoSequenceSource'):
        if x.find('.//Sequence').get('ObjectURef')==seq.get('ObjectUID'):
            dur=x.find('OriginalDuration')
            if dur is not None:dur.text=str(new[-1][1]*T)
    for name in ('MZ.InPoint','MZ.OutPoint','MZ.WorkInPoint','MZ.WorkOutPoint','Monitor.ProgramZoomOut','TL.SQVisibleBaseTime'):
        k=seq.find('Node/Properties/'+name)
        if k is not None:k.text=str(remap(int(k.text)))
    cur=remap(position)
    (w/'restore.txt').write_text(str(cur),'ascii')
    seq.find('Node/Properties/MZ.EditLine').text=str(cur)
    (w/'stage.prproj').write_bytes(gzip.compress(X.tostring(r,encoding='UTF-8',xml_declaration=True),mtime=0))
def verify(prev,project,document,subs):
    assert same(src,before(src)) and visible(Document(src))==text
    assert clean(''.join(p.text for p in Document(document).paragraphs))==''.join(text)
    assert captions(project)==new and subs.read_bytes()==write_srt(new)
    a,v,m,c,t=tree(prev);b,v2,m2,c2,t2=tree(project)
    assert (v,m,t)==(v2,m2,t2) and len(a)-30==len(b) and len(c2)==602
    for i,j in enumerate(order):
        if i not in [587,588,589]:assert c2[i]==c[j]
        else:
            assert c2[i][0]==c[j][0] and c2[i][2:]==[0,(new[i][1]-new[i][0])*T]
            if i==588:assert c2[i][1]==c[j][1]
    print('OK',len(new),'cues',sum(map(len,v)),'video clips',tc(new[-1][1]),'delta',delta)
if __name__=='__main__':
    word()
    stage(before(pr),165536*T)
    verify(before(pr),w/'stage.prproj',w/full.name,w/srt.name)
    for a,b,t in new[587:591]:print(tc(a),tc(b),t)
