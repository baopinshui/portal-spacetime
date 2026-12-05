from pathlib import Path
import json
import shutil
import sys

w = Path(__file__).resolve().parent
sys.path.insert(0, str(w.parent/'line-sync-1204'))
from examine import Document, caps, lines, source, full, old_doc, strip_brackets

lo, hi = 265, 269
assert lines == caps and len(lines) == 490
cut = lines[lo:hi]
assert cut[0].startswith('比如，我们需要合适的坐标变形') and cut[-1].endswith('几何中心的固有时。')
assert lines[hi] == '但是，物理图像的描述是准确的。'
paras = [p.text for p in Document(source).paragraphs]
i = paras.index(cut[0])
assert paras[i-1:i+5] == lines[lo-1:hi+1]
whole = ''.join(cut)
assert ''.join(old_doc).count(whole)==1
expected = [paras[:i]+paras[i+4:], [t.replace(whole,'') for t in old_doc]]
assert strip_brackets(''.join(expected[1])) == ''.join(lines[:lo]+lines[hi:])
for f in (source, full):
    dest = w/('before-'+f.name)
    if not dest.exists(): shutil.copy2(f, dest)
    assert f.read_bytes() == dest.read_bytes()
(w/'expected.json').write_text(json.dumps(expected,ensure_ascii=False),'utf8')

def quoted(t):
    return '"' + t.replace('"','""').replace('\r','" & vbCr & "') + '"'

code = '''Option Explicit
Dim app,fs,lines,full,lineCut,fullCut
Set fs=CreateObject("Scripting.FileSystemObject")
Set app=GetObject(,"Word.Application")
Function activeDoc(name)
 Dim d
 Set d=app.Documents.Item(name)
 If LCase(d.FullName)<>LCase(fs.GetAbsolutePathName(name)) Or d.ReadOnly Or d.TrackRevisions Then Err.Raise 5,,"Document status"
 Set activeDoc=d
End Function
Function cutRange(doc,first,span,following)
 Dim x,y
 Set x=doc.Content.Duplicate
 With x.Find
  .ClearFormatting
  .Text=first
  .Forward=True
  .MatchCase=True
  .MatchWildcards=False
  .Wrap=0
  If Not .Execute Then Err.Raise 5,,"Passage not found"
 End With
 Set y=doc.Range(x.Start,x.Start+Len(span))
 If y.Text<>span Or doc.Range(y.End,y.End+Len(following)).Text<>following Then Err.Raise 5,,"Passage changed"
 Set cutRange=y
End Function
'''
code += f'Set lines=activeDoc({quoted(source.name)})\nSet full=activeDoc({quoted(full.name)})\n'
for var,doc,text in [('lineCut','lines','\r'.join(cut)+'\r'),('fullCut','full',whole)]:
    code += f'Set {var}=cutRange({doc},{quoted(cut[0])},{quoted(text)},{quoted(lines[hi])})\n'
code += 'lineCut.Delete\nfullCut.Delete\nlines.Save\nfull.Save\n'
for doc in ['lines','full']:
    code += f'{doc}.ExportAsFixedFormat fs.GetAbsolutePathName("tmp\\chapter-five-cut-asides\\{doc}.pdf"),17\n'
(w/'edit.vbs').write_text(code.replace('\n','\r\n'),'utf-16')
