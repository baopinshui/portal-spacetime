from pathlib import Path
from docx import Document
from lxml import etree as X
from zipfile import ZipFile
import json, math
D=Path("tmp/line-sync-clock-values")
tr=json.loads(Path("tmp/time-machine-flyby/track.json").read_text('utf8'))
beta=math.hypot(*tr["speed"]); k=math.sqrt(1-beta**2)
subs={205:{"t1":"10","t2":f"{10*k:.0f}"},206:{"？？":f"{tr['enter']*k/24:.1f}"},207:{"t3":f"{(tr['flyby']-tr['exit'])/24:.2f}","t4":f"{tr['flyby']*k/24:.2f}"}}
src=Document(D/"live-before.docx")
expected=[p.text for p in src.paragraphs]
vbs=['Option Explicit','Dim w,d,r,s,p,n,f','Set w=GetObject(,"Word.Application")','Set d=w.Documents.Item("讲稿_一行一屏.docx")','Set f=CreateObject("Scripting.FileSystemObject")','If LCase(d.FullName)<>LCase(f.GetAbsolutePathName("讲稿_一行一屏.docx")) Then Err.Raise 5']
for i,pairs in subs.items():
 t=expected[i]
 vbs+=['Set r=d.Content.Duplicate','With r.Find','.ClearFormatting','.Text="'+t+'"','.MatchWildcards=False','.MatchCase=True','.Wrap=0','If Not .Execute Then Err.Raise 5,,"稿件已变化"','End With','p=r.Start']
 for token,value in sorted(pairs.items(),key=lambda pair:-t.index(pair[0])):
  assert t.count(token)==1
  j=t.index(token)
  vbs+=[f'Set s=d.Range(p+{j},p+{j+len(token)})',f'If s.Text<>"{token}" Then Err.Raise 5',f's.Text="{value}"']
  t=t[:j]+value+t[j+len(token):]
 expected[i]=t
 src.paragraphs[i].text=t
vbs+=['d.Save','WScript.Echo "saved"']
(D/'apply.vbs').write_text('\r\n'.join(vbs),'utf-16')
(D/'expected.json').write_text(json.dumps(expected,ensure_ascii=False),'utf8')
src.save(D/'latest.docx')
print(subs)
