from stage import *
def stats(f):
 s=f.stat()
 return [s.st_ino,s.st_size,s.st_mtime_ns]
def collect():
 data=[]
 for j in clips:
    if j==422:continue
    f=Path(rows[j][4])
    assert f.suffix=='.mp4' and f.resolve().parent==media and f.stem.startswith(('第六节_','第八节_'))
    assert [q for q in rows if q[4]==str(f)]==[rows[j]]
    alt=[]
    if f.stat().st_nlink>1:
        alt=[g for extra in ('out/','') for g in w.parent.glob('chapter-eight-*/'+extra+f.name) if g.is_file() and f.samefile(g)]
        assert len(alt)+1==f.stat().st_nlink
    data.append((j,str(f),stats(f),[str(g) for g in alt]))
 for j in ids:
    f=src/ext[j][0]
    assert f.stat().st_nlink==1
    data.append((j,str(w/'before/examples/weyl-flight'/f.name),stats(f),[]))
 t=w/'retire.json'
 assert not t.exists() and len(data)==54
 t.write_text(json.dumps(data,ensure_ascii=False,indent=1),'utf8')
 print(len(data),'old media',sum(r[2][1] for r in data),'bytes',sum(len(r[3])for r in data),'linked intermediates')
def files():
 return json.loads((w/'retire.json').read_text('utf8'))
def release():
 log=(w/'install-reply.txt').read_text('utf-8-sig')
 assert log.startswith('OK Updated 43 local 1 total ') and (root/'剪辑/传送门.prproj').is_file(),log
 # Only check references needed for safe removal. No playback or changes to the saved project.
 doc=ET.fromstring(gzip.decompress((root/'剪辑/传送门.prproj').read_bytes()))
 refs={os.path.normcase(str(Path(elem.text)))for tag in ['FilePath','ActualMediaFilePath'] for elem in doc.iter(tag) if elem.text and Path(elem.text).is_absolute()}
 paths=[];links=[]
 for j,old,st,alias in files():
    f=Path(old)
    if j<20:
        assert j in ids and f.parent==w/'before/examples/weyl-flight'
        new=src/f.name
        assert item(j).samefile(new)
    else:
        assert j in clips and j!=422 and f.parent==media and old==rows[j][4]
        new=newfile(j)
        assert new.samefile(output(j)) and os.path.normcase(str(new)) in refs,new
    assert os.path.normcase(str(f)) not in refs,f
    if not f.exists():continue
    assert stats(f)==st and not new.samefile(f) and f.resolve()==f,(j,st,stats(f))
    for a in alias:
        g=Path(a)
        assert g.resolve()==g and g.name==f.name and g.relative_to(w.parent).parts[0].startswith('chapter-eight-') and os.path.normcase(str(g)) not in refs
        if g.samefile(new):continue
        assert f.samefile(g)
        links.append((g,new))
    paths.append(str(f))
 for g,new in links:
    tmp=g.with_suffix('.updated.tmp')
    assert not tmp.exists()
    os.link(new,tmp)
    os.replace(tmp,g)
    assert g.samefile(new)
 (w/'old-paths.json').write_text(json.dumps(paths,ensure_ascii=False,indent=1),'utf8')
 print(len(paths),'unreferenced previous files',len(links),'links updated',flush=True)
def check_removed():
 for j,old,st,alias in files():
    assert not Path(old).exists(),old
    for path in alias:assert Path(path).samefile(newfile(j))
 assert Path(rows[422][4]).is_file()
 print('Retired',len(files()),'previous files. Preserved shared clip.')
if __name__=='__main__':
 {'collect':collect,'release':release,'check':check_removed}[sys.argv[1]]()
