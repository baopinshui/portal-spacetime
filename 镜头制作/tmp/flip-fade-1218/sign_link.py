from sign_light import *
from urllib.parse import quote
report=root/'视频输出'/'v3.3_光谱渐变更新'
oldinfo=json.loads((work/'checked.json').read_text('utf8'))
def offer():
    for j,entry in enumerate(oldinfo,421):
        old=Path(entry[4]); new=old.with_name(old.stem+'_门牌光照连续.mp4')
        alias=output(422) if j==422 else recall.p/old.name
        assert old.parent==media and old.resolve()==old and new.resolve()==new
        assert old==[recall.bg,media/'第六节_双门复合运动接竖轴翻转_光谱渐变.mp4'][j-421]
        yield j,entry,old,new,alias
def prepare():
    saved=tracks()
    jobs=[]
    for j,entry,old,new,alias in offer():
        assert saved[j]==entry and old.samefile(alias) and old.stat().st_nlink==2
        verify(work/f'{j}.mp4',entry[2]-entry[1])
        if not new.exists():os.link(work/f'{j}.mp4',new)
        assert new.samefile(work/f'{j}.mp4')
        jobs.append([entry[1],entry[2],old.name,new.name])
    js=(w.parent/'chapter-eight-clock-edges/relink.jsx').read_text('utf8')
    js=js.replace('/chapter-eight-clock-edges/','/flip-fade-1218/sign-light/').replace('jobs.length!==3||jobs[0][0]!==135268||jobs[2][1]!==136167','jobs.length!==2||jobs[0][0]!==160260||jobs[1][1]!==161028')
    js=js[:js.index('var jobs=')]+'var jobs='+json.dumps(jobs,ensure_ascii=False)+';\n '+js[js.index('if(!s||'):]
    assert '135268' not in js and 'chapter-eight-clock-edges/' not in js
    (w/'signlink.jsx').write_text(js,'utf8')
    print('prepared',jobs)
def update(old,new):
    doc=report/'新旧画面对照.html'
    def url(path):return quote(os.path.relpath(path,report).replace('\\','/'),safe='/._')
    for p,a,b in [(doc,url(old),url(new)),(report/'逐段清单.csv',str(old),str(new))]:
        buf=p.read_bytes()
        if b.encode() in buf:continue
        assert buf.count(a.encode())==1,p
        p.write_bytes(buf.replace(a.encode(),b.encode()))
    sp.run([ff,'-v','error','-nostdin','-threads','2','-ss',str(218/60),'-i',new,'-frames:v','1','-filter_threads','1','-vf','scale=960:540:in_color_matrix=bt709:out_color_matrix=bt601:out_range=pc:flags=lanczos+accurate_rnd,format=yuvj444p','-q:v','2','-threads','1','-y',report/'frames/422after.jpg'],check=True)
    shutil.copyfile(work/'A门牌接缝对照.png',report/'A门牌接缝对照.png')
def release():
    assert (w/'signlink-reply.txt').read_text('utf-8-sig').startswith('OK Relinked 2 media ')
    project=ET.fromstring(gzip.decompress((root/'剪辑/传送门.prproj').read_bytes()))
    refs={Path(x.text) for tag in ['FilePath','ActualMediaFilePath'] for x in project.iter(tag) if x.text and Path(x.text).is_absolute()}
    for j,e,old,new,alias in offer():
        assert new in refs and old not in refs and alias not in refs
        assert new.samefile(work/f'{j}.mp4') and old not in (new,alias)
        assert alias.samefile(new) or alias.samefile(old)
    for j,e,old,new,alias in offer():
        if j==422:update(old,new)
        if not alias.samefile(new):
            fresh=alias.with_suffix('.light.tmp')
            assert not fresh.exists() and alias.resolve()==alias
            os.link(new,fresh);os.replace(fresh,alias)
        assert alias.samefile(new) and old not in refs and old.parent==media
        if old.exists():
            assert old.stat().st_nlink==1 and not old.samefile(new)
            old.unlink()
        print('Retired',old.name)
if __name__=='__main__':
    if 'prepare' in sys.argv:prepare()
    if 'release' in sys.argv:release()
