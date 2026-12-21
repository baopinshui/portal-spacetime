from pathlib import Path
import sys
w=Path(__file__).resolve().parent
driver=w.parents[1]/'elastic-view/render_extended.py'
sys.path.insert(0,str(driver.parent))
s=driver.read_text('utf8')
anchor="exec(compile(source,str(HERE/'render_movie.py'),'exec'),globals())"
assert s.count(anchor)==1
s=s.replace(anchor,"source=source.replace(\"'-c:v','libx264','-crf','16'\",\"'-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-crf','15'\")\n"+anchor)
exec(compile(s,str(driver),'exec'),{'__file__':str(driver),'__name__':'__main__'})
