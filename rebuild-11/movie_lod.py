from pathlib import Path
import sys
R=Path(__file__).resolve().parents[1];p=R/'elastic-view/make_lod.py'
source=p.read_text(encoding='utf8').replace("FOLDER=ROOT/'examples'/'elastic-results'","FOLDER=ROOT/'examples'/'extended-results'")
source=source.replace("FOLDER.glob('*.psolid.gz')","[FOLDER/(name+'.psolid.gz') for name in sys.argv[1:]]")
exec(compile(source,str(p),'exec'),dict(__file__=str(p),__name__='__main__'))
