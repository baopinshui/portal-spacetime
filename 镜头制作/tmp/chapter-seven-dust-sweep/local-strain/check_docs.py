from pathlib import Path
from zipfile import ZipFile
from lxml import etree as ET
from PIL import Image,ImageDraw,ImageChops
import pypdfium2 as pdf
import numpy as np

w=Path(__file__).resolve().parent;root=w.parents[2]
old='此处，颜色标识相对位移大小。';new='此处，颜色标识应变大小。'
def paras(path):
    with ZipFile(path) as f:r=ET.fromstring(f.read('word/document.xml'))
    ns={'w':r.nsmap['w']};return [''.join(p.xpath('.//w:t/text()',namespaces=ns)) for p in r.xpath('//w:p',namespaces=ns)]
for j,name in enumerate(['讲稿_一行一屏.docx','讲稿.docx']):
    a=paras(w/('before-'+name));b=paras(root/name)
    assert sum(t.count(old) for t in a)==1 and [t.replace(old,new) for t in a]==b
    a=pdf.PdfDocument(w/('before-'+name+'.pdf'));b=pdf.PdfDocument(w/(name+'.pdf'))
    assert len(a)==len(b)
    texts=[];changed=[]
    for i in range(len(b)):
        pa,pb=a[i],b[i];ta,tb=pa.get_textpage(),pb.get_textpage()
        u=ta.get_text_range();v=tb.get_text_range();texts.append((''.join(u.split()),''.join(v.split())))
        assert v.strip() and '\ufffd' not in v
        orig=pa.render(scale=1.5).to_pil().convert('RGB');newim=pb.render(scale=1.5).to_pil().convert('RGB')
        diff=ImageChops.difference(orig,newim).getbbox()
        if diff:
            changed.append(i+1)
            newim.save(w/f'稿{j}-页{i+1}.png')
            search=tb.search('颜色标识');hit=search.get_next()
            if hit:
                l,bottom,right,top=tb.get_charbox(hit[0]);y=int((pb.get_height()-top)*1.5)
                newim.crop((0,max(0,y-75),newim.width,min(newim.height,y+105))).save(w/f'稿{j}-定点.png')
    assert ''.join(t[0] for t in texts).replace(old,new)==''.join(t[1] for t in texts)
    print(name,'pages',len(b),'visually changed',changed)
