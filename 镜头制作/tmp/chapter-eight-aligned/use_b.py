import deploy
from deploy import *
dest=work/'B'
deploy.work=dest
deploy.links=[[a,b,n,n.replace('_门对齐.mp4','_门对齐_靠近下门仰看.mp4')] for a,b,_,n in links[2:]]
samples=[232,356,450,496,590,748,910,1048,1090,1091,1160,1342,1343,1594]
if sys.argv[1]=='install':
    first=links[1][-1]
    assert (dest/first).read_bytes()==(media/first).read_bytes()
    for a,b,source,name in deploy.links:
        src=dest/source
        assert (work/'A'/source).read_bytes()==(media/source).read_bytes()
        proof(src,b-a,(1920,1080))
        if not (media/name).exists():shutil.copy2(src,media/name)
        assert src.read_bytes()==(media/name).read_bytes()
    (dest/'edits.json').write_text(json.dumps(deploy.links,ensure_ascii=False),'utf8')
    for name in ['check','relink']:
        s=(work/(name+'.jsx')).read_text('utf-8-sig').replace(work.as_posix()+'/',dest.as_posix()+'/')
        s=re.sub(r'var samples=\[.*?\]','var samples='+str([base+k for k in samples]),s)
        (work/(name+'b.jsx')).write_text(s,'utf-8-sig')
else:
    deploy.verify()
    sheet=Image.new('RGB',(960,540))
    for k in samples:
        pic=Image.open(dest/f'pr-{base+k}.png').convert('RGB').resize((480,270),Image.Resampling.LANCZOS)
        ref=Image.open(dest/f'ref{k}.png').convert('RGB')
        delta=cv2.absdiff(np.asarray(pic)[:235],np.asarray(ref)[:235]).mean()
        print(k,round(delta,3))
        assert delta<4
        sel=[590,910,1048,1343]
        if k in sel:
            j=sel.index(k)
            sheet.paste(pic,(480*(j%2),270*(j//2)))
    sheet.save(dest/'proof.jpg',quality=96)
