from pathlib import Path
w=Path(__file__).resolve().parent.parent/'chapter-five-flat-exterior'
source=(w/'encode.py').read_text('utf8')
# Feed the same delivery frames and use the encoding settings of the original cuts.
source=source.replace("for first, length, title in clips:", "for first, length, title in clips[1:]:")
source=source.replace('(title + ".mp4")','(title + "_右侧大标记.mp4")')
exec(compile(source,str(w/'encode.py'),'exec'),{'__file__':str(w/'encode.py')})
