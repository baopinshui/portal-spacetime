"""Install the verified renders at the exact media locations used by the saved sequence."""
import shutil, subprocess
from verify import *
project=root/'剪辑/传送门.prproj'
original=project.read_bytes()
tree=E.fromstring(gzip.decompress(original))
paths=[elt.text for elt in tree.iter('ActualMediaFilePath')]
intervals=track_rows(project)
prev=work/'previous'
def offline():
    proc=subprocess.check_output(['tasklist.exe','/FI','IMAGENAME eq Adobe Premiere Pro.exe','/FO','CSV','/NH'])
    assert b'adobe premiere pro.exe' not in proc.lower(), 'Premiere is running'
    assert project.read_bytes()==original
offline()
assert not (work/'before.prproj').exists()
for a,b,name,_,v in rows:
    m=media/name
    assert paths.count(str(m))==1 and m.is_file(),m
    assert ('传送门','VideoClipTrack',str(v),'ClipItems',a*T,b*T) in intervals
    assert m.samefile(prior_dir/'export'/name) and not m.samefile(export/name)
    assert m.read_bytes()!=(export/name).read_bytes()
    proof(export/name,b-a)
prev.mkdir(exist_ok=True)
shutil.copy2(project,work/'before.prproj')
assert (work/'before.prproj').read_bytes()==original
for a,b,name,_,v in rows:
    shutil.copy2(media/name,prev/name)
    assert (prev/name).read_bytes()==(media/name).read_bytes()
    stage=work/('ready_'+name)
    shutil.copy2(export/name,stage)
    assert stage.read_bytes()==(export/name).read_bytes()
offline()
changed=[]
try:
    for a,b,name,_,v in rows:
        assert (media/name).samefile(prior_dir/'export'/name)
        os.replace(work/('ready_'+name),media/name)
        changed.append(name)
    for a,b,name,_,v in rows:
        proof(media/name,b-a)
        assert (media/name).read_bytes()==(export/name).read_bytes()
        assert (prev/name).read_bytes()==(prior_dir/'export'/name).read_bytes()
except BaseException:
    for name in changed:
        shutil.copy2(prev/name,work/('restore_'+name))
        os.replace(work/('restore_'+name),media/name)
    raise
print('Media installed and verified. Project binary unchanged',project.read_bytes()==original,'items',len(intervals))
