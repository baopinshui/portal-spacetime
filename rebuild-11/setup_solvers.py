from pathlib import Path
import shutil
R=Path(__file__).resolve().parents[1];O=R/'rebuild-11'
for kind,src in [('rel','offline-solid/roll/rel'),('soft','offline-solid/roll/soft')]:
 d=O/kind;d.mkdir(exist_ok=True)
 for name in ['solver.cpp','solid.py','build.cmd']:
  shutil.copy2(R/src/name,d/name)
 p=d/'solver.cpp';s=p.read_text();s=s.replace('L=PI*.12/2','L=.3')
 start=s.index(' double s=q[2],x=q[0]');end=s.index(' double ac=',start)
 roll=s[s.index(' // Axial roll.',start):end]
 s=s[:start]+''' double s=q[2],x=q[0],f=1,df=0,b=s,bp=1,bpp=0,c2=0,dc2=0;
 if(s<L){double z=(s+L)/(2*L);f=z*z*z*(10+z*(-15+6*z));df=30*z*z*(1-z)*(1-z)/(2*L);}
'''+roll+s[end:]
 p.write_text(s)
 p=d/'solid.py';p.write_text(p.read_text().replace('np.pi*.12/2','.3'))
for kind,src,names in [('hardflip','offline-solid/si',['hard_rigid.py','hard_elastic.py','hard_reader.py']),('hardroll','offline-solid/roll',['hard.py','hard_reader.py','modal.py'])]:
 d=O/kind;d.mkdir(exist_ok=True)
 for name in names:
  s=(R/src/name).read_text(encoding='utf8').replace('np.pi*.12/2','.3').replace('h=.12','h=2*.3/np.pi')
  if name=='hard_rigid.py':
   a=s.index(' inside=np.abs(s)<L;');b=s.index(' a=-V*V/D*f;',a)
   s=s[:a]+' b=s;bp=np.ones_like(s);bpp=np.zeros_like(s);c2=np.zeros_like(s);dc2=np.zeros_like(s)\n'+s[b:]
  if name=='hard_elastic.py':s=s.replace('PMAX=16;FINE_DT=1/240','PMAX=4;FINE_DT=1/120')
  (d/name).write_text(s,encoding='utf8')
print('Prepared new-metric solvers: L=a=.3; b=s; N=1+alpha*x; original material laws retained.')
