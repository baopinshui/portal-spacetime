import sys,os,zipfile
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2])
sys.path.insert(0,'tmp/chapter-six-intuition')
from captions import *
cs=captions(sys.argv[1] if len(sys.argv)>1 else '剪辑/传送门.prproj')
for j,(a,b,t) in enumerate(cs,1):
 if 128000<a<136800 or 73200<a<74600: print(j,a,b,t)
def paras(p):return [''.join(t.text or '' for t in x.findall('.//{*}t')) for x in E.fromstring(zipfile.ZipFile(p).read('word/document.xml')).findall('.//{*}p')]
for i,line in enumerate(paras('讲稿_一行一屏.docx')):
 if 483<=i<502: print(i,line)
