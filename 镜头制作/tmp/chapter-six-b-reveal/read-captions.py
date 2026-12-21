import sys
from pathlib import Path
sys.path.insert(0,'tmp/chapter-six-intuition')
from captions import captions
for row in captions(next(Path('剪辑').glob('传送门.prproj'))):
 if 78800<row[0]<79900: print(row)
