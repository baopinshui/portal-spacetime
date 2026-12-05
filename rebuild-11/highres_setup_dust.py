from pathlib import Path
import shutil
O=Path(__file__).resolve().parent;R=O.parent;H=O/'highres';D=H/'dust-precision';D.mkdir(exist_ok=True)
for name in ['transfer.py','compute.py']:
 s=(R/'offline-dust/precision'/name).read_text()
 s=s.replace('L=m.pi*h/2','L=a0').replace("L=mp.pi*mp.mpf('.12')/2","L=mp.mpf('.3')")
 s=s.replace('b=a0-h*C;bp=S;bpp=C/h;c2=C*C;dc2=-2*C*S/h','b=L*(1-2*z);bp=one;bpp=0;c2=0;dc2=0')
 if name=='transfer.py':
  s=s.replace("C=m.sin(m.pi*z);S=m.cos(m.pi*z);b=one*3/10-h*C","C=0;S=one;b=one*3/10*(1-2*z)")
 (D/name).write_text(s)
d=H/'dust-roll';d.mkdir(exist_ok=True)
s=(R/'offline-dust/roll/solve.py').read_text().replace('R,A,H=2.,.3,.12','R,A,H=2.,.3,.6/np.pi').replace('L=np.pi*H/2','L=A')
s=s.replace("(HERE.parents[1]/'proper-portal/core.js')","(HERE.parents[2]/'proper-portal/core.js')")
(d/'solve.py').write_text(s)
print('Prepared high-resolution dust solvers.')
