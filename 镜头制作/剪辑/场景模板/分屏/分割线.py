"""Premiere 分屏分割线。帧号以开始推入为零，跨剪点保持连续。"""
from PIL import Image, ImageDraw


def _ease(t):
    t = max(0.0, min(1.0, t))
    return t**3 * (10 + t * (-15 + 6 * t))


def divider(edge, length, frame, *, exit_frame=None, horizontal=False, scale=1.0, gap=0):
    """返回 PIL RGBA 窄条及左上角位置。exit_frame 是恢复全屏的第一帧。"""
    level = _ease(frame / 17.0)
    if exit_frame is not None:
        level *= 1.0 - _ease((frame - (exit_frame - 18)) / 18.0)
    outer, inner = [max(1, round(w * scale)) for w in (5, 2)]
    middle = (outer - 1) // 2
    strip = Image.new('RGBA', (outer, length))
    draw = ImageDraw.Draw(strip)
    for width, rgb, alpha in [(outer, (35, 35, 37), 175), (inner, (251, 250, 246), 255)]:
        ink = (*rgb, round(alpha * level))
        for lo, hi in ((0, length // 2 - gap), (length // 2 + gap, length)):
            draw.line((middle, lo, middle, hi), fill=ink, width=width)
    origin = round(edge) - middle
    if horizontal:
        return strip.transpose(Image.Transpose.TRANSPOSE), (0, origin)
    return strip, (origin, 0)


def draw_divider(image, edge, frame, *, exit_frame=None, horizontal=False, gap=0):
    """在已拼好的画面上绘制，不改变原图层的底色。gap 为中心留白的半宽。"""
    length = image.width if horizontal else image.height
    strip, xy = divider(edge, length, frame, exit_frame=exit_frame, horizontal=horizontal,
                        scale=image.height / 1080, gap=gap)
    if image.mode == 'RGBA':
        image.alpha_composite(strip, dest=xy)
    elif image.mode == 'RGB':
        image.paste(strip, xy, strip)
    else:
        raise ValueError('Expected an RGB or RGBA image')
