from pathlib import Path
from importlib import util
import sys,runpy
w=Path(__file__).resolve().parent;root=w.parents[1]
sys.path.insert(0,str(root/'elastic-view'))
import chapter_film_color
chapter_film_color.film_shader=lambda source,capture:source
driver=w.parent/'chapter-seven-center-pull/render_shot.py'
for tag,case,frames in [('pull','center-pull',[0,28,54]),('volume','flip-limit',[155,247,372,609])]:
 sys.argv=[str(driver),str(w/('control-'+tag+'.mp4')),'--capture='+str(w.parent/('chapter-seven-'+case)/'capture'),'--frames='+','.join(map(str,frames))]
 runpy.run_path(str(driver),run_name='__main__')
