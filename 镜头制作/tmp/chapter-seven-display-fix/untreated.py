from pathlib import Path
import sys,runpy
w=Path(__file__).resolve().parent;root=w.parents[1]
sys.path.insert(0,str(root/'elastic-view'))
import chapter_film_color
chapter_film_color.film_shader=lambda source,capture:source
driver=w.parent/'chapter-seven-center-pull/render_shot.py'
for tag,case,frames in [('pull','center-pull',range(55)),('volume','flip-limit',range(155,611))]:
 sys.argv=[str(driver),str(w/('untreated-'+tag+'.mp4')),'--capture='+str(w.parent/('chapter-seven-'+case)/'capture'),'--frames='+','.join(map(str,frames))]
 runpy.run_path(str(driver),run_name='__main__')
