import pypdfium2 as pdf, numpy as np
from pathlib import Path
from PIL import Image
root=Path(__file__).parent
old=pdf.PdfDocument(root/'../line-sync-1217-space/proof.pdf')
def show(name,pre):
 doc=pdf.PdfDocument(root/name)
 sheet=Image.new('RGB',(900,((len(doc)+4)//5)*258),'#bbb')
 for i in range(len(doc)):
    page=doc[i]
    txt=page.get_textpage().get_text_range()
    im=page.render(scale=1).to_pil().convert('RGB')
    im.save(root/(pre+str(i+1)+'.png'))
    thumb=im.copy()
    thumb.thumbnail((178,256))
    sheet.paste(thumb,(180*(i%5),258*(i//5)))
    ink=np.array(im).min(2)<195
    y,x=np.where(ink)
    assert min(y)>10 and min(x)>10 and max(y)<im.height-10 and max(x)<im.width-10
    assert '\ufffd' not in txt
    if pre=='p':
        ref=old[i].render(scale=1).to_pil().convert('RGB')
        print(i+1,round(np.abs(np.array(ref,dtype=int)-np.array(im,dtype=int)).mean(),3))
    if '时差' in txt or '口袋空间' in txt or '下一级' in txt:print(name,i+1,txt[:30],txt[-30:])
 sheet.save(root/(pre+'-all.png'))
show('proof.pdf','p')
show('live-proof.pdf','l')
