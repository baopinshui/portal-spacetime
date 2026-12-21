from pathlib import Path
import sys, uuid, shutil
from docx.oxml import parse_xml
from docx.text.paragraph import Paragraph
w = Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'line-sync-1204'))
from examine import *

def live_paras(name):
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','pkg':'http://schemas.microsoft.com/office/2006/xmlPackage'}
    xml=X.parse(str(w/(name+'.xml')))
    paras=xml.xpath('//pkg:part[@pkg:name="/word/document.xml"]//w:body/w:p',namespaces=ns)
    return [Paragraph(parse_xml(X.tostring(p)),None).text for p in paras]


print('live source changes',[(op,i,j,k,l, [q[:150] for q in live_paras('lines')[k:l]]) for op,i,j,k,l in diffs([p.text for p in d.paragraphs],live_paras('lines'))])
print('full changes',[(op,i,j,k,l) for op,i,j,k,l in diffs(old_doc,live_paras('full'))])
