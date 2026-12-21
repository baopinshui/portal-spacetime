from qc import *
import csv
def newfile(j):
 p=Path(rows[j][4])
 return p.with_name(p.stem+'_光谱渐变.mp4')
def preflight():
 data=[[j,rows[j][1],rows[j][2],rows[j][3],Path(rows[j][4]).as_posix(),newfile(j).as_posix()]for j in clips]
 (w/'jobs.jsxinc').write_text('('+json.dumps(data,ensure_ascii=False)+')','utf8')
 shutil.copyfile(w.parent/'chapter-nine-clock-recall/live.ps1',w/'live.ps1')
def put():
 assert len(clips)==44 and len(ids)==11
 for j in clips+ids:
    test(j)
    assert (stage/f'proof{j}.json').is_file()
 for j in clips:
    f=newfile(j)
    if not f.is_file():os.link(output(j),f)
    assert f.samefile(output(j))
    verify(f,size(j))
 update_ext()
def update_ext():
 backup=w/'before'/'examples/weyl-flight';backup.mkdir(parents=True,exist_ok=True)
 for i in ids:
    f=item(i)
    b=backup/f.name
    orig=src/f.name
    if not b.exists():os.link(orig,b)
    if orig.stat().st_size!=b.stat().st_size:assert orig.samefile(f)
 for i in ids:
    f=item(i);orig=src/f.name
    if orig.samefile(f):continue
    tmp=src/(f.name+'.spectral.new')
    if not tmp.exists():os.link(f,tmp)
    assert tmp.samefile(f)
    os.replace(tmp,orig)
    assert orig.samefile(f)
    print('UPDATED',orig.name)
if __name__=='__main__':
 preflight()
 if 'put' in sys.argv:put()
