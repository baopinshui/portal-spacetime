from pathlib import Path
import json,difflib
B=Path.cwd();D=B/'tmp/sync1941';old=json.loads((B/'剪辑/字幕切分/同步_20261124/字幕行.json').read_text(encoding='utf8'))
s=(B/'剪辑/字幕切分/prepare_sync_20261124.py').read_text(encoding='utf8');s=s[s.index('source=B/'):s.index('import unicodedata')]
from docx import Document
from docx.oxml.ns import qn
import re
exec(s)
print(len(old),len(lines))
for t,i,j,k,l in difflib.SequenceMatcher(None,old,lines,autojunk=False).get_opcodes():
 if t!='equal':print(i,j,k,l,old[i:j],'=>',lines[k:l])
(D/'lines.json').write_text(json.dumps(lines,ensure_ascii=False),encoding='utf8')
