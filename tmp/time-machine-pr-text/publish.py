from pathlib import Path
import shutil,os,hashlib
D=Path('tmp/time-machine-pr-text')
for p in [Path('讲稿.docx'),Path('剪辑/传送门_字幕.srt'),Path('剪辑/传送门.prproj')]:
 assert p.read_bytes()==(D/('before-'+p.name)).read_bytes()
for p in [Path('讲稿.docx'),Path('剪辑/传送门_字幕.srt'),Path('剪辑/传送门.prproj')]:
 temp=D/('publish-'+p.name);shutil.copy2(D/p.name,temp);os.replace(temp,p)
 assert p.read_bytes()==(D/p.name).read_bytes()

