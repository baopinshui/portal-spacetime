import sys,os,zipfile
from pathlib import Path
w=Path.cwd();os.chdir('../..');sys.path.insert(0,'tmp/chapter-six-intuition')
from captions import *
def paragraphs(p):return [''.join(t.text or '' for t in x.iter('{*}t')) for x in []] or [''.join(t.text or '' for t in x.findall('.//{*}t')) for x in E.fromstring(zipfile.ZipFile(p).read('word/document.xml')).findall('.//{*}p')]
cs=captions('剪辑/传送门.prproj')
for j,(a,b,t) in enumerate(cs[471:478],472):print(j,a,b,t)
import difflib
a=paragraphs('tmp/line-sync-1216-weyl/讲稿_一行一屏.docx');b=paragraphs('讲稿_一行一屏.docx')
print(len(a),len(b),[(i,j) for t,i,j,k,l in difflib.SequenceMatcher(None,a,b).get_opcodes() if t!='equal'][:20])
print(Path('剪辑/传送门_字幕.srt').read_text('utf-8-sig').split('\n\n')[473])
print(cs[-1])
os.chdir(w);sys.path.insert(0,'../chapter-eight-desk-fade')
from scene import *
for i in (858,1050,1210):print(i,local(pose(i)['eye']))
print(pose(859))
