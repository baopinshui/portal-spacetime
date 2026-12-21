from pathlib import Path
import win32com.client as com,shutil
w=Path(__file__).resolve().parent
f=w.parents[1]/'讲稿_一行一屏.docx'
app=com.GetActiveObject("Word.Application")
d=next(x for x in app.Documents if Path(x.FullName)==f)
assert not d.ReadOnly and not d.TrackRevisions
changes=[('再说会和乐，如果有观众曾看过optozorax的','会','回'),('对于光也是同理，在重力出现的xxx秒后，','xxx','约2.01'),('在门框厚20cm，光速取到国际单位制结果的情景下，','20cm','18cm')]
if not (w/'disk.docx').exists():shutil.copy2(f,w/'disk.docx')
d.Save()
if not (w/'live.docx').exists():shutil.copy2(f,w/'live.docx')
before=d.Content.Text
after=before
for context,old,new in changes:
    assert before.count(context)==1 or before.count(context.replace(old,new))==1,context
    after=after.replace(context,context.replace(old,new))
undo=app.UndoRecord
undo.StartCustomRecord('同步和乐措辞和两处数值')
try:
    for context,old,new in changes:
        if context not in before:continue
        r=d.Content.Duplicate
        assert r.Find.Execute(FindText=context,Forward=True,Wrap=0,MatchWildcards=False,Format=False) and r.Text==context
        start=r.Start+context.index(old)
        x=d.Range(start,start+len(old))
        assert x.Text==old
        x.Text=new
        print(new,x.Information(3))
    assert d.Content.Text==after
finally:undo.EndCustomRecord()
d.Save()
d.ExportAsFixedFormat(str(w/'lines.pdf'),17)
print(d.Saved,d.ComputeStatistics(2))
