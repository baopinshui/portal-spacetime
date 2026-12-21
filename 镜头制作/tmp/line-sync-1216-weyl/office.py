import win32com.client as com
from pathlib import Path
import json,sys,shutil
w=Path(__file__).resolve().parent
base=w.parents[1];src=base/'讲稿_一行一屏.docx'
old=json.loads((w/'unmodified.json').read_text('utf8'))
new=json.loads((w/'expectedparas.json').read_text('utf8'))
ed=json.loads((w/'edits.json').read_text('utf8'))
def wordstr(s):return s.replace('\n','\v')
def content(lst):return ''.join(wordstr(p)+'\r' for p in lst)
def showdiff(a,b):
 z=next((i for i in range(min(len(a),len(b))) if a[i]!=b[i]),min(len(a),len(b)))
 return len(a),len(b),z,repr(a[z-10:z+45]),repr(b[z-10:z+45])
def getlive():
 app=com.GetActiveObject('Word.Application')
 d=next(x for x in app.Documents if Path(x.FullName)==src)
 assert not d.TrackRevisions and not d.ReadOnly and d.Saved
 return app,d
def inspect():
 app,d=getlive()
 a=d.Content.Text
 print('saved, matches disk',d.Saved,a==content(old),showdiff(a,content(old)),d.Content.Start,d.Content.End)
 assert a==content(old)
def render(target,prefix):
 app=com.DispatchEx('Word.Application')
 assert app.Documents.Count==0
 app.Visible=False;app.DisplayAlerts=0
 try:
  app.AutomationSecurity=3
  for filename,out in [('讲稿_一行一屏.docx','lines'),('讲稿.docx','full')]:
   d=app.Documents.Open(str(target/filename),ConfirmConversions=False,ReadOnly=True,AddToRecentFiles=False,Visible=False)
   try:
    d.Repaginate()
    d.ExportAsFixedFormat(str(w/(prefix+out+'.pdf')),17)
    print(out,d.ComputeStatistics(2),d.Paragraphs.Count,flush=True)
   finally:d.Close(0)
 finally:app.Quit(0)
def change(revert=False):
 app,d=getlive()
 start=content(new if revert else old)
 end=content(old if revert else new)
 assert d.Content.Text==start,showdiff(d.Content.Text,start)
 assert Path(d.FullName)==src
 if not revert:
  assert (w/('before-'+src.name)).read_bytes()==src.read_bytes()
 undo=app.UndoRecord
 undo.StartCustomRecord('同步逐行稿校对' if not revert else '撤回本次校对')
 try:
  for e in reversed(ed):
   k=e['paragraph']
   head=d.Paragraphs(k+1).Range.Start
   a,b=e['old'],e['new']
   ch=e['ops']
   if revert:
    offset=0;ch=[]
    for i,j,t in e['ops']:
     ch.append((i+offset,i+offset+len(t),a[i:j]))
     offset+=len(t)-(j-i)
    a,b=b,a
   assert d.Paragraphs(k+1).Range.Text==wordstr(a)+'\r'
   for i,j,t in reversed(ch):
    r=d.Range(head+i,head+j)
    assert r.Text==wordstr(a[i:j])
    r.Text=wordstr(t)
   assert d.Paragraphs(k+1).Range.Text==wordstr(b)+'\r',(e,d.Paragraphs(k+1).Range.Text)
  assert d.Content.Text==end,showdiff(d.Content.Text,end)
 except Exception:
  undo.EndCustomRecord()
  if d.Content.Text!=start:d.Undo(1)
  assert d.Content.Text==start
  raise
 else:undo.EndCustomRecord()
 d.Save()
 assert d.Saved and d.Content.Text==end
 print('Word live, saved',len(ed),d.Paragraphs.Count,d.ComputeStatistics(2))
 if not revert:d.ExportAsFixedFormat(str(w/'live-lines.pdf'),17)
if __name__=='__main__':
 for task in sys.argv[1:]:
  if task=='probe':inspect()
  if task=='proof':render(w,'staged-')
  if task=='edit':change()
  if task=='undo':change(True)
