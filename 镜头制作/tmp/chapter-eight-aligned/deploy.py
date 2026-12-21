from video import *
import shutil,re,gzip,xml.etree.ElementTree as ET
from collections import Counter
def prepare():
    for a,b,orig,nm in links:
        src=work/'A'/nm
        proof(src,b-a,(1920,1080))
        if not (media/nm).exists():shutil.copy2(src,media/nm)
        assert src.read_bytes()==(media/nm).read_bytes()
    (work/'edits.json').write_text(json.dumps(links,ensure_ascii=False),'utf8')
    s=(early/'relink.jsx').read_text('utf-8-sig').replace(early.name,work.name)
    (work/'relink.jsx').write_text(s,'utf-8-sig')
    s=(prior/'check.jsx').read_text('utf-8-sig').replace(prior.name,work.name)
    s=re.sub(r'var samples=\[.*?\]','var samples='+str([base+k for k in frames]),s)
    (work/'check.jsx').write_text(s,'utf-8-sig')
    shutil.copy2(work/'probe.jsx',work/'after.jsx')
def verify():
    os.chdir(root)
    sys.path.insert(0,str(tmp/'chapter-six-intuition'))
    from captions import captions
    code=(tmp/'chapter-seven-gravity-orbit/verify.py').read_text('utf8')
    exec(code[code.index('def contents'):code.index('def alpha')],globals())
    before=work/'before.prproj';after=media.parent/'传送门.prproj'
    a,b=contents(before),contents(after)
    print('removed and added',sum((a-b).values()),sum((b-a).values()))
    assert a-b==Counter(video_row(0,l,r,x) for l,r,x,y in links)
    assert b-a==Counter(video_row(0,l,r,y) for l,r,x,y in links)
    assert captions(before)==captions(after)
    print('captions unchanged',len(captions(after)))
    paths=[i.text for i in ET.fromstring(gzip.decompress(after.read_bytes())).iter('ActualMediaFilePath')]
    assert all(str(media/name) in paths for a,b,x,name in links)
    os.chdir(work)
def film(v):
    proof(work/cases[v],count,(1920,1080))
    sp.run([ff,'-v','error','-xerror','-i',work/cases[v],'-f','null','-'],check=True)
if __name__=='__main__':
    for p in sys.argv[1:]:
        if p in cases:film(p)
        elif p=='prepare':prepare()
        elif p=='verify':verify()
