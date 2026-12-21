import sys
from pathlib import Path
sys.path.insert(0,'tmp/chapter-six-intuition')
from captions import captions
for a,b,t in captions(next(Path('剪辑').glob('传送门.prproj'))):
 if any(x in t for x in ("和乐","惯性力","平行移动","加速度计","自转")):print(a,b,round((b-a)/60,1),t)

