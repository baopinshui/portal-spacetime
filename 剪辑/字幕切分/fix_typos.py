from pathlib import Path
from docx import Document
import re,json,shutil,datetime,unicodedata
O=Path(r'D:\传送门\剪辑\字幕切分');B=O/('错字修正前备份_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'));B.mkdir()
changes=[('二位类比','二维类比'),('他有很多有趣的性质','它有很多有趣的性质'),('打开应该半径','打开一个半径'),('连接到是','连接的是'),('我们定以','我们定义'),('看到球形虫洞较为相似','看到与球形虫洞较为相似'),('轻松的折出','轻松地折出'),('严格的求出','严格地求出'),('简单粗暴的加上','简单粗暴地加上'),('更内禀的说','更内禀地说'),('更仔细的审视','更仔细地审视'),('清晰的展现','清晰地展现'),('”一个运动的传送门','“一个运动的传送门'),('怎样运动？“','怎样运动？”'),('taa=10s','t_aa=10s'),('分形状图像','分形图像')]
report={}
for name in ['讲稿.docx','讲稿_一行一屏.docx']:
 path=Path('D:/传送门')/name;shutil.copy2(path,B/name);d=Document(path);before=''.join(p.text for p in d.paragraphs);expected=before;counts={}
 for old,new in changes:
  counts[old]=expected.count(old);assert counts[old]==1,(name,old,counts[old]);expected=expected.replace(old,new)
 for p in d.paragraphs:
  for old,new in changes:
   while old in p.text:
    a=p.text.index(old);b=a+len(old);offset=0;touched=[]
    for r in p.runs:
     end=offset+len(r.text)
     if offset<b and end>a:touched.append((offset,end,r))
     offset=end
    assert touched
    for i,(s,e,r) in enumerate(touched):r.text=r.text[:max(0,a-s)]+(new if i==0 else '')+r.text[min(b-s,e-s):]
 assert ''.join(p.text for p in d.paragraphs)==expected
 d.save(path);report[name]=counts
natural=''.join(p.text for p in Document('D:/传送门/讲稿.docx').paragraphs)
screens=[]
for p in Document('D:/传送门/讲稿_一行一屏.docx').paragraphs:
 t=p.text
 if p._p.xpath('./w:pPr/w:numPr'):t='一，'+t
 screens.extend(s for s in t.split('\n') if s.strip())
assert re.sub(r'（[^（）]*）|\([^()]*\)','',natural)==''.join(screens)
def count(s):return sum(.5 if c.isascii() and c.isalpha() else 1 for c in s if unicodedata.category(c)[0] not in 'PZC')
assert len(screens)==180 and max(map(count,screens))<=30
report.update(screens=180,max_width=max(map(count,screens)),backup=str(B),text_equal_excluding_parentheses=True)
(O/'错字修正核验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False))
