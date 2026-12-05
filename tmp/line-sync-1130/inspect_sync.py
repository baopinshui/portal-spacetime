from read_caps import *
for i in range(128,139):print(i+1,int(a[i][0])//4233600000,int(a[i][1])//4233600000,caps[i])
print("full based on pr",strip_brackets(''.join(p.text for p in d_full.paragraphs))==''.join(caps))
for i,p in enumerate(d_full.paragraphs):
 if any(c in p.text for c in caps[132:135]):print('paragraph',i,[(j,r.text[max(0,r.text.find(caps[132])-30):r.text.find(caps[132])+185] if caps[132] in r.text else r.text[:70]) for j,r in enumerate(p.runs)])
