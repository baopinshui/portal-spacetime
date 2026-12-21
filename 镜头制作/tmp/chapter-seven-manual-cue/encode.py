import sys
from manual import w,old,cuts,names,release
sys.path.insert(0,str(old))
import film

film.w=w
film.first_clear=release
film.boundaries=cuts
film.names=names
for slot in sys.argv[1:]:film.encode(int(slot))
