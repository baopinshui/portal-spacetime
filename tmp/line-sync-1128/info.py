from read_caps import *
for i,p in enumerate(d.paragraphs):
 if '刚才的这些结果' in p.text or '零厚度门参数' in p.text:
  print(i,[(j,d.paragraphs[j].text[:120]) for j in range(i-3,i+6)])
print('fullasides',re.findall(r'（[^（）]*）|\([^()]*\)',''.join(p.text for p in d_full.paragraphs)))
print('groups/paragraphs',len(groups),len(d_full.paragraphs))
print('select',[(g[:18],g[-20:]) for g in groups if '刚才的这些结果' in g])
