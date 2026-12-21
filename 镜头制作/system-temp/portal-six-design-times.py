import sys
from pathlib import Path
sys.path.insert(0,'tmp/chapter-six-intuition')
from captions import captions
for a,b,t in captions(next(Path('剪辑').glob('传送门.prproj'))):
 if 79500<a<83500:print(a,b,round((b-a)/60,1),t)
