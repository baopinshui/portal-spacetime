from pathlib import Path
from shutil import copyfile
d=Path('tmp/desk-depth')
src=Path('tmp/desk-color')
# Change the generated film scene and its source builder together.
old='''  paper(8.7,6.7,.012,3.65,4.65,.10,1);paper(8.8,6.4,.031,3.4,4.38,-.22,3);'''
book='''  book(10.5,7.05,.06,3.33,4.0,.63,-.48,ink);
  book(10.33,7.15,.69,3.12,3.88,.59,-.67,ink,4);'''
notes='''  for(const [x,y,a] of [[8.18,-4.36,-.16],[8.01,4.08,-.2],[12.3,4.76,.7]])
    slab(x,y,.013,.91,.31,.018,a,[.79,.67,.34],M.matte,.008);'''
new='''  // Paper stacks that straddle the mat are supported by the mat top.
  const matTop=.002+.024, tabBottom=matTop+.002, tabTop=tabBottom+.018;
  const sheet=tabTop+.004, nextSheet=sheet+.014+.004;
  paper(8.7,6.7,sheet,3.65,4.65,.10,1);paper(8.8,6.4,nextSheet,3.4,4.38,-.22,3);'''
newbook='''  const rearBook=nextSheet+.014+.004;
  book(10.5,7.05,rearBook,3.33,4.0,.63,-.48,ink);
  book(10.33,7.15,rearBook+.63,3.12,3.88,.59,-.67,ink,4);'''
newnotes='''  for(const [x,y,a,z] of [[8.18,-4.36,-.16,tabBottom],[8.01,4.08,-.2,tabBottom],[12.3,4.76,.7,.013]])
    slab(x,y,z,.91,.31,.018,a,[.79,.67,.34],M.matte,.008);'''
pairs=[(old,new),(book,newbook),(notes,newnotes)]
# Other edges of the same mat also lie under two stacks. Keep every entire stack coherent.
for a,b in [('paper(-9.7,-3.96,.016','paper(-9.7,-3.96,matTop+.004'),('paper(-8.45,-4.30,.036','paper(-8.45,-4.30,matTop+.024'),('book(-10.03,-3.72,.057','book(-10.03,-3.72,matTop+.045'),('[-9.85,-5.16,.416],[-9.93,-2.6,.42]','[-9.85,-5.16,matTop+.404],[-9.93,-2.6,matTop+.408]'),('paper(10.4,-4.06,.018','paper(10.4,-4.06,sheet'),('paper(11.35,-3.83,.038','paper(11.35,-3.83,nextSheet'),('paper(9.60,-3.69,.060','paper(9.60,-3.69,nextSheet+.018'),('[9.05,-4.90,.155],[10.93,-3.32,.175]','[9.05,-4.90,nextSheet+.135],[10.93,-3.32,nextSheet+.155]')]:pairs.append((a,b))
h=(src/'desk.html').read_text(encoding='utf-8')
for a,b in pairs:
 assert h.count(a)==1,a
 h=h.replace(a,b)
(src/'desk.html').write_text(h,encoding='utf-8')
p=src/'build.py';s=p.read_text(encoding='utf-8-sig');anchor="write('desk.html',h)"
s=s.replace(anchor,'\n'.join('edit('+repr(a)+','+repr(b)+')' for a,b in pairs)+'\n'+anchor);p.write_text(s,encoding='utf-8-sig')
copyfile(src/'desk.html',d/'desk.html');copyfile(src/'scene.js',d/'scene.js');copyfile(src/'render.cjs',d/'render.cjs')
