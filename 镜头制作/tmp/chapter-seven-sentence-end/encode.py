import sys
from shotplan import w,old,cut,name,release_frame
sys.path.insert(0,str(old))
import film

# Use the same drawn cards, type, camera fade and colour conversion.
film.w=w
film.first_clear=release_frame
film.boundaries=cut
film.names=[name]
film.encode(0)
