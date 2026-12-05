from pathlib import Path
from weld import weld
q=Path('tmp/seam-audit')
for name in ['fold','flat','local','curv','band']:
 path=q/name/'desk.html';s=path.read_text(encoding='utf8');path.write_text(weld(s),encoding='utf8')
