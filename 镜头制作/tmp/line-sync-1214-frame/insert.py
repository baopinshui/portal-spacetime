from pathlib import Path
import sys,os,shutil,uuid,gzip,zipfile,base64
w=Path(__file__).resolve().parent
os.chdir(w.parents[1])
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import *
sys.path.insert(0,str(w.parent/'chapter-six-intuition'))
from captions import captions
from collections import Counter
text='我们还可以考察门框和物体交互的行为。'
src=w.parent/'chapter-eight-fall-eye'/'slow'
def scripts():
    for op in ('open','close','check'):
        v=(src/(op+'.jsx')).read_text('utf-8-sig').replace(src.as_posix(),w.as_posix())
        if op=='check':v=re.sub(r'var samples=\[.*?\]', 'var samples=[134286,134287,134400,134538,134539]',v)
        (w/(op+'.jsx')).write_text(v,'utf-8-sig')
def stage():
    global root,ids,starts,ends
    assert lines[477]==text and width(text)==17
    assert caps[470]==lines[470].replace('xxx','约2.01') and lines[:470]+[caps[470]]+lines[471:477]+lines[478:]==caps
    assert starts[477]==ends[476]==134287
    assert len(caps)==530 and not long
    fix=round(Fraction(int(width(text)*2)*150,23)+30)
    assert fix==252
    for path in (source,full,project,srt):
        backup=w/('before-'+path.name)
        if path==project:backup=w/('saved' if '--put' in sys.argv else 'initial-')/path.name
        backup.parent.mkdir(exist_ok=True)
        if not backup.exists():shutil.copy2(path,backup)
        assert backup.read_bytes()==path.read_bytes()
    v=''.join(old_doc)
    assert strip_brackets(v)==''.join(lines[:477]+lines[478:])
    anchor=lines[476]
    assert v.count(anchor)==1 and (anchor+lines[478]) in v
    with ZipFile(full) as z,ZipFile(w/full.name,'w') as dest:
        doc=X.fromstring(z.read('word/document.xml'))
        leaf,=[el for el in doc.iter(qn('w:t')) if anchor in (el.text or '')]
        leaf.text=leaf.text.replace(anchor,anchor+text)
        for item in z.infolist():
            data=X.tostring(doc,encoding='UTF-8',xml_declaration=True,standalone=True) if item.filename=='word/document.xml' else z.read(item)
            dest.writestr(item,data)
    assert [p.text for p in Document(w/full.name).paragraphs]==[p.replace(anchor,anchor+text) for p in old_doc]
    assert strip_brackets(''.join(p.text for p in Document(w/full.name).paragraphs))==''.join(lines)
    stagecode=(w.parent/'line-sync-1214-gravity/stage.py').read_text('utf8')
    exec(stagecode[stagecode.index('root=X.fromstring(gzip'):stagecode.index('assert max(content_end')],globals())
    assert max(content_end(t) for t in tracks if t.tag!='CaptionDataClipTrack')==starts[477]
    exec(stagecode[stagecode.index('tr,=[tr for tr'):stagecode.index('assert len(refs)==')],globals())
    exec(stagecode[stagecode.index('def reword('):stagecode.index('timing=list(zip')],globals())
    assert len(refs)==len(caps)
    insert=clone(refs[477])
    it,_,_,clip,block=nodes(insert)
    reword(block,text)
    assert clip.findtext('.//InPoint')=='0'
    clip.find('.//OutPoint').text=str(fix*T)
    items.insert(477,insert)
    old=captions(project)
    want=old[:477]+[(starts[477],starts[477]+fix,text)]+[(a+fix,b+fix,t) for a,b,t in old[477:]]
    for j in range(477,len(want)):
        ref=items[j];ref.set('Index',str(j))
        it=nodes(ref)[0]
        it.find('.//Start').text=str(want[j][0]*T)
        it.find('.//End').text=str(want[j][1]*T)
    end=want[-1][1]
    exec(stagecode[stagecode.index('for n in root.xpath'):stagecode.index('stage=w/')],globals()|{'end':end})
    staged=w/'stage.prproj'
    staged.write_bytes(gzip.compress(X.tostring(root,encoding='UTF-8',xml_declaration=True),compresslevel=4,mtime=0))
    assert captions(staged)==want
    original=X.fromstring(gzip.decompress(project.read_bytes()))
    changed=Counter(x.tag for x,y in zip(original,root) if X.tostring(x)!=X.tostring(y))
    assert len(root)==len(original)+5 and changed['CaptionDataClipTrackItem']==53
    assert set(changed)<={'CaptionDataClipTrackItem','CaptionDataClipTrack','Sequence','AudioSequenceSource','VideoSequenceSource'},changed
    def sr(seq):
        def stamp(f):
            ms=(f*1000+30)//60
            return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
        return ('\r\n\r\n'.join(f'{i+1}\r\n{stamp(a)} --> {stamp(b)}\r\n{t}' for i,(a,b,t) in enumerate(seq))+'\r\n').encode('utf-8-sig')
    assert srt.read_bytes()==sr(old)
    (w/srt.name).write_bytes(sr(want))
    assert all(r==l2 for (_,r,_),(l2,_,_) in zip(want[476:],want[477:]))
    print('inserted',want[476:479],want[-1],changed)
    if '--put' in sys.argv:
        assert (w/'close-reply.txt').read_text('utf-8-sig').startswith('OK CLOSED')
        assert project.read_bytes()==(w/'saved'/project.name).read_bytes()
        assert (w/'reviewed.docx').read_bytes()==(w/full.name).read_bytes()
        for f in (full,srt,source):assert f.read_bytes()==(w/('before-'+f.name)).read_bytes()
        replace=[(w/full.name,full),(w/srt.name,srt),(staged,project)]
        done=[]
        try:
            for srcfile,dst in replace:
                tmp=w/('put-'+dst.name)
                shutil.copy2(srcfile,tmp);os.replace(tmp,dst);done.append(dst)
                assert dst.read_bytes()==srcfile.read_bytes()
        except Exception:
            for dst in done:shutil.copy2(w/'saved'/dst.name if dst==project else w/('before-'+dst.name),dst)
            raise
        print('installed')
if __name__=='__main__':
    scripts()
    stage()
