"""Use the existing full-resolution movie renderer with the rigid layout."""
import pathlib
HERE = pathlib.Path(__file__).resolve().parent
source = (HERE/'render_movie.py').read_text(encoding='utf8')
needle = "exec(compile(source,str(HERE/'render_native.py'),'exec'),globals())"
assert needle in source
source = source.replace(needle, "from overview_layout import reposition_shader\nsource=source.replace('p,_,_=program(source)', 'source=reposition_shader(source);p,_,_=program(source)')\n" + needle)
exec(compile(source, str(HERE/'render_movie.py'), 'exec'), globals())
