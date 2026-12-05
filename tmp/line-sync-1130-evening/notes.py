from read_caps import *
for i,p in enumerate(d_full.paragraphs):
 if '(' in p.text or '（' in p.text or '而与闵氏时空B' in p.text:
  print(i,p.text[:115] if '而与闵氏时空B' not in p.text else p.text[max(0,p.text.index('而与闵氏时空B')-50):p.text.index('而与闵氏时空B')+170])
print('all full asides',[m[:150] for m in re.findall('（[^（）]*）|\([^()]*\)',''.join(p.text for p in d_full.paragraphs))])
