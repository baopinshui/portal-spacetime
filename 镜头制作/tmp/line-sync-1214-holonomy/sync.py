from pathlib import Path
import os,sys,uuid,base64,gzip,shutil
w=Path(__file__).resolve().parent
os.chdir(w.parents[1])
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import *
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
sdir=w.parent/'line-sync-1214-frame'
for nm in ['open','close','check']:
 s=(sdir/(nm+'.jsx')).read_text('utf-8-sig').replace(sdir.as_posix(),w.as_posix())
 if nm=='check':s=re.sub('var samples=\\[.*?\\]','var samples=[138903,138904,139145,139174,139175]',s)
 (w/(nm+'.jsx')).write_text(s,'utf-8-sig')
assert len(caps)==len(lines)==531 and not long
assert [i for i,(a,b) in enumerate(zip(caps,lines)) if a!=b]==[495]
assert lines[495]==caps[495].replace('此外','再说回和乐') and starts[495]==138904
assert all(t in ''.join(lines) for t in ('约2.01秒','门框厚18cm'))
changes=[('此外，如果有观众曾看过optozorax的',lines[495]),(lines[470].replace('约2.01','xxx'),lines[470]),(lines[483].replace('18cm','20cm'),lines[483])]
for f in (full,srt,project,source):
 name=('saved-' if f==project and '--put' in sys.argv else 'before-')+f.name
 if not (w/name).exists():shutil.copy2(f,w/name)
 assert f.read_bytes()==(w/name).read_bytes()
if '--put' not in sys.argv:
 with ZipFile(full) as src,ZipFile(w/full.name,'w') as dst:
    for obj in src.infolist():
        raw=src.read(obj)
        if obj.filename=='word/document.xml':
            for a,b in changes:
                assert raw.count(a.encode())==1
                raw=raw.replace(a.encode(),b.encode())
        dst.writestr(obj,raw)
assert strip_brackets(''.join(p.text for p in Document(w/full.name).paragraphs))==''.join(lines)
old=captions(project)
assert old==captions(w/('before-'+project.name))
sc=(w.parent/'line-sync-1214-gravity/stage.py').read_text('utf8')
exec(sc[sc.index('root=X.fromstring(gzip'):sc.index('assert max(content_end')])
assert max(content_end(t) for t in tracks if t.tag!='CaptionDataClipTrack')==starts[495]
exec(sc[sc.index('tr,=[tr for tr'):sc.index('def clone(')])
exec(sc[sc.index('def reword('):sc.index('timing=list(zip')])
assert len(refs)==531 and [int(nodes(r)[0].findtext('.//Start') or 0)//T for r in refs]==starts
shift=round(Fraction(int(width(lines[495])*2)*150,23)+30)-(ends[495]-starts[495])
assert shift==39
want=old[:495]+[(starts[495],ends[495]+shift,lines[495])]+[(a+shift,b+shift,t) for a,b,t in old[496:]]
for j in range(495,len(refs)):
 it,_,_,clip,block=nodes(refs[j])
 if j==495:
    reword(block,lines[j])
    assert clip.findtext('.//InPoint')=='0'
    clip.find('.//OutPoint').text=str((want[j][1]-want[j][0])*T)
 it.find('.//Start').text=str(want[j][0]*T)
 it.find('.//End').text=str(want[j][1]*T)
end=want[-1][1]
exec(sc[sc.index('for n in root.xpath'):sc.index('stage=w/')])
stage=w/'stage.prproj'
stage.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),mtime=0))
assert captions(stage)==want
orig=X.fromstring(gzip.decompress(project.read_bytes()))
changed=Counter(x.tag for x,y in zip(orig,root) if X.tostring(x)!=X.tostring(y))
print(changed, want[495:497],end)
assert len(orig)==len(root) and changed['CaptionDataClipTrackItem']==36
assert set(changed)-{'CaptionDataClipTrackItem','Sequence','AudioSequenceSource','VideoSequenceSource'}=={nodes(refs[495])[-1].tag,nodes(refs[495])[3].tag}
def sr(seq):
 def stamp(f):
    ms=(f*1000+30)//60
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
 return ('\r\n\r\n'.join(f'{i+1}\r\n{stamp(a)} --> {stamp(b)}\r\n{t}' for i,(a,b,t) in enumerate(seq))+'\r\n').encode('utf-8-sig')
assert srt.read_bytes()==sr(old)
(w/srt.name).write_bytes(sr(want))
if '--put' in sys.argv:
 assert (w/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
 assert (w/'proof.pdf').exists()
 done=[]
 try:
    for staged,dest in [(w/full.name,full),(w/srt.name,srt),(stage,project)]:
        tmp=w/('install-'+dest.name)
        shutil.copy2(staged,tmp);os.replace(tmp,dest);done.append(dest)
        assert staged.read_bytes()==dest.read_bytes()
 except Exception:
    for dest in done:shutil.copy2(w/(('saved-' if dest==project else 'before-')+dest.name),dest)
    raise
 print('Installed')
