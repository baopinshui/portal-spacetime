import sys
sys.path.insert(0,'tmp/chapter-six-intuition')
from captions import captions
for a,b,s in captions('剪辑/传送门.prproj'):
 if 79500<a<82300: print(a,b,s)
