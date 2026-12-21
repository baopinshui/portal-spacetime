from pathlib import Path
p=Path('tmp/line-sync-1130-evening')
s=Path('tmp/line-sync-1130/build.py').read_text('utf-8-sig')
a=s.index('assert len(caps)');b=s.index('root=X.',a)
s=s[:a]+'''assert len(caps)==467 and len(lines)==468 and caps[133]==''.join(lines[133:135])
lines=lines[:133]+[''.join(lines[133:135])]+lines[135:]
assert [i for i,(a0,b0) in enumerate(zip(caps,lines)) if a0!=b0]==[148,149]
assert max(map(width,lines))<=30 and ''.join(caps)==strip_brackets(''.join(p.text for p in d_full.paragraphs))
old=''.join(caps[148:150]);new=''.join(lines[148:150])
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with ZipFile(full) as f,ZipFile(D/full.name,'w') as out:
 for e in f.infolist():
  data=f.read(e)
  if e.filename=='word/document.xml':
   xml=X.fromstring(data)
   found=0
   for para in xml.xpath('.//w:body/w:p',namespaces=ns):
    nodes=para.xpath('./w:r/w:t',namespaces=ns)
    text=''.join(t.text or '' for t in nodes)
    if old not in text:continue
    pivot=text.index(old);found+=1
    index=[(n,k) for n in nodes for k in range(len(n.text or ''))]
    for op,i,j,k,l in reversed(difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes()):
     if op=='equal':continue
     n0,pos=index[pivot+i]
     for n,off in reversed(index[pivot+i:pivot+j]):
      n.text=n.text[:off]+n.text[off+1:]
     n0.text=n0.text[:pos]+new[k:l]+n0.text[pos:]
   assert found==1
   data=X.tostring(xml,encoding='UTF-8',xml_declaration=True,standalone=True)
  out.writestr(e,data)
assert [p.text.replace(old,new) for p in d_full.paragraphs]==[p.text for p in Document(D/full.name).paragraphs]
'''+s[b:]
s=s.replace('a[132]','a[148]').replace('range(132,','range(148,').replace('tested[:132]==a[:132]','tested[:148]==a[:148]').replace('tested[132:]','tested[148:]').replace('tested[133:]','tested[149:]').replace('tested[132:135]','tested[148:150]')
(p/'build.py').write_text(s,'utf8')
