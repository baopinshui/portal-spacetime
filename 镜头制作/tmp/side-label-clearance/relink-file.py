from pathlib import Path
import gzip,os,json,time
import xml.etree.ElementTree as ET
from collections import Counter
w=Path(__file__).resolve().parent
root=w.parents[1]
project=root/'剪辑/传送门.prproj'
reader=lambda path:json.loads(path.read_text('utf-8-sig'))
old=reader(w/'before.json')
new=reader(w/'updated.json')
changed=[(Path(a['path']),Path(b['path'])) for a,b in zip(old,new) if a['path']!=b['path']]
original=project.read_bytes()
raw=gzip.decompress(original)
xml=ET.fromstring(raw)
expected={'Name':3,'ClipName':1,'RelativePath':1,'FilePath':1,'Title':1,'ActualMediaFilePath':1}
updated=raw
for a,b in changed:
 assert b.is_file() and b.parent==a.parent
 refs=Counter(node.tag for node in xml.iter() if node.text and node.text.endswith(a.name))
 assert refs==expected,(a.name,refs)
 source=a.name.encode(); target=b.name.encode()
 assert updated.count(source)==8 and target not in updated
 updated=updated.replace(source,target)
reverse=updated
for a,b in changed:reverse=reverse.replace(b.name.encode(),a.name.encode())
assert reverse==raw
ET.fromstring(updated)
(w/f'before-ondisk-{time.time_ns()}.prproj').write_bytes(original)
stage=project.with_name('侧标更新.inprogress.prproj')
with stage.open('xb') as f:f.write(gzip.compress(updated,compresslevel=6,mtime=0))
assert gzip.decompress(stage.read_bytes())==updated and project.read_bytes()==original
os.replace(stage,project)
assert gzip.decompress(project.read_bytes())==updated
labels=w.parent/'film-parameter-overlay'
snapshot=(w/'live.json').read_text('utf-8-sig')
for a,b in changed:snapshot=snapshot.replace(a.name,b.name)
verified=json.loads(snapshot)
assert [(z['a'],z['b'],z['path']) for z in verified['list'] if z['v']==1]==[(z['a'],z['b'],z['path']) for z in new]
(labels/'delivered.json').write_text(snapshot,'utf-8')
(labels/'manifest.json').write_bytes((w/'updated.json').read_bytes())
print(len(changed),'source movies relinked;',len(old),'timeline overlays intact')
