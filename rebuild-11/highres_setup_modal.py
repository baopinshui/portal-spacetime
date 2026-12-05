from pathlib import Path
import shutil
O=Path(__file__).resolve().parent;R=O.parent;H=O/'highres'
for kind in ['hardflip','hardroll']:
 d=H/kind;d.mkdir(parents=True,exist_ok=True)
 for p in (O/kind).glob('*.py'):shutil.copy2(p,d/p.name)
 src=R/'offline-solid'/('si' if kind=='hardflip' else 'roll')/'audit_hard.py';shutil.copy2(src,d/'audit_hard.py')
 if kind=='hardflip':
  p=d/'hard_elastic.py';p.write_text(p.read_text().replace('PMAX=4;FINE_DT=1/120','PMAX=16;FINE_DT=1/240'))
  # Only the central case remains in the eleven-scene inventory.
  p=d/'audit_hard.py';p.write_text(p.read_text().replace("for label in ['near','center','far']:","for label in ['center']:"))
print('Prepared isolated high-resolution modal solvers.')
