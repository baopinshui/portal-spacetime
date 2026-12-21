from pathlib import Path
import win32com.client as com
w=Path(__file__).resolve().parent
app=com.DispatchEx('Word.Application')
assert app.Documents.Count==0
try:
 for file,pdf in [('讲稿.docx','proof.pdf'),('before-讲稿_一行一屏.docx','live-proof.pdf')]:
    doc=app.Documents.Open(str(w/file),ConfirmConversions=False,ReadOnly=True,AddToRecentFiles=False,Visible=False)
    try:
        doc.Repaginate()
        doc.ExportAsFixedFormat(str(w/pdf),17)
        print(file,doc.ComputeStatistics(2),doc.Paragraphs.Count,flush=True)
    finally:doc.Close(0)
finally:app.Quit(0)
