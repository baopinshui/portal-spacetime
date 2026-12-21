from functools import lru_cache
from itertools import groupby

from fontTools.ttLib import TTFont
from PIL import ImageFont


@lru_cache(maxsize=None)
def coverage(path, index):
    with TTFont(path, fontNumber=index, lazy=True) as face:
        return frozenset(face.getBestCmap())


@lru_cache(maxsize=None)
def math_face(size):
    return ImageFont.truetype('C:/Windows/Fonts/cambria.ttc', size, index=1)


def font_runs(text, primary):
    fallback = math_face(primary.size)
    primary_chars = coverage(primary.path, primary.index)
    math_chars = coverage(fallback.path, fallback.index)

    def face_for(char):
        if ord(char) in primary_chars:
            return primary
        if ord(char) in math_chars:
            return fallback
        raise ValueError(f'Missing glyph U+{ord(char):04X} in {text!r}')

    return [(''.join(chars), face) for face, chars in groupby(text, face_for)]
