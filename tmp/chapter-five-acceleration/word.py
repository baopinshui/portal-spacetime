import sys,shutil,json
from pathlib import Path
sys.path.insert(0,'tmp/line-sync-1204')
from examine import *
w=Path(__file__).resolve().parent
assert diffs(caps,lines)==[('replace',260,263,260,263)]
assert len(lines)==490 and max(width(t) for t in lines)<=30
orig=''.join(caps[260:263]);new=''.join(lines[260:263])
assert ''.join(old_doc).count(orig)==1
expected=[t.replace(orig,new) for t in old_doc]
assert strip_brackets(''.join(expected))==''.join(lines)
shutil.copy2(full,w/'before-讲稿.docx')
(w/'word-expected.json').write_text(json.dumps(expected,ensure_ascii=False),'utf8')
(w/'lines.json').write_text(json.dumps(lines,ensure_ascii=False),'utf8')
def v(s):return '"'+s.replace('"','""')+'"'
code=['Option Explicit','Dim w,d,src,r,fs','Set fs=CreateObject("Scripting.FileSystemObject")','Set w=GetObject(,"Word.Application")','Set d=w.Documents.Item("讲稿.docx")','Set src=w.Documents.Item("讲稿_一行一屏.docx")','If LCase(d.FullName)<>LCase(fs.GetAbsolutePathName(d.Name)) Or d.ReadOnly Or d.TrackRevisions Then Err.Raise 5,,"Target"','If LCase(src.FullName)<>LCase(fs.GetAbsolutePathName(src.Name)) Then Err.Raise 5,,"Source"','Function locate(doc,s)','Dim r','Set r=doc.Content.Duplicate','With r.Find','.ClearFormatting','.Text=s','.Forward=True','.MatchCase=True','.MatchWildcards=False','.Wrap=0','If Not .Execute Then Err.Raise 5,,"Text not found: " & s','End With','If r.Text<>s Then Err.Raise 5,,"Search mismatch"','Set locate=r','End Function']
for line in lines[260:263]:code.append('Set r=locate(src,'+v(line)+')')
code.append('Set r=locate(d,'+v(orig)+')')
for old,modified in zip(caps[260:263],lines[260:263]):
 left=0
 while old[left]==modified[left]:left+=1
 right=0
 while right<min(len(old),len(modified))-left and old[-right-1]==modified[-right-1]:right+=1
 code+=['Set r=locate(d,'+v(old)+')',f'Set r=d.Range(r.Start+{left},r.End-{right})','r.Text='+v(modified[left:len(modified)-right])]
code+=['d.Save',r'd.ExportAsFixedFormat fs.GetAbsolutePathName("tmp\chapter-five-acceleration\review.pdf"),17','WScript.Echo "synced full manuscript"']
(w/'word.vbs').write_text('\r\n'.join(code),'utf-16')

