from pathlib import Path
from fractions import Fraction
from difflib import SequenceMatcher
from docx import Document
from docx.oxml.ns import qn
from collections import Counter
from base64 import b64decode
from lxml import etree as X
from zipfile import ZipFile
import struct,copy,re,sys,unicodedata,hashlib,json
from math import floor
B=Path.cwd();D=B/'tmp/line-sync-1204'
source=B/'讲稿_一行一屏.docx';full=B/'讲稿.docx'
project=B/'剪辑/传送门.prproj';srt=B/'剪辑/传送门_字幕.srt'
s=(B/'剪辑/字幕切分/prepare_sync_20261124.py').read_text('utf8')
exec(s[s.index('source=B/'):s.index('# Preserve original manuscript')])
r=(B/'tmp/line-sync-1202c/read_caps.py').read_text('utf8')
exec(r[r.index("exec((B/'tmp/chapter-two"):r.index("s=(B/'剪辑")])
T=4233600000
rows=sorted(a,key=lambda r:int(r[0]));starts=[int(x[0])//T for x in rows];ends=[int(x[1])//T for x in rows]
old_doc=[p.text for p in Document(full).paragraphs]
def diffs(a,b):
 return [(op,i,j,k,l) for op,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if op!='equal']
if __name__=='__main__':
 print('Doc source',len(lines),'captions',len(caps),'groups',len(groups),'full paras',len(old_doc),'max',max(map(width,lines)),'long',long)
 for op,i,j,k,l in diffs(caps,lines):
  print(op,i,j,'=>',k,l,repr(caps[i:j]),repr(lines[k:l]))
 print('gaps (first index following gap, frames)',[(i,starts[i]-ends[i-1],starts[i],caps[i][:22]) for i in range(1,len(rows)) if starts[i]!=ends[i-1]])
 old=strip_brackets(''.join(old_doc));new=''.join(lines)
 print('script diffs')
 for op,i,j,k,l in diffs(old,new):
  print(op,repr(old[max(0,i-14):i]),repr(old[i:j]),repr(new[k:l]),repr(old[j:j+14]))
 print('subtitle area',[(i,starts[i],ends[i],caps[i]) for i in range(len(rows)) if 71000<starts[i]<75050])

