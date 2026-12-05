from pathlib import Path

from manim import *
from PIL import Image


class ThinGateSI(Scene):
    def construct(self):
        assets = Path('tmp/rim-si')
        cream, gold, blue = '#FFF4D8', '#FFD378', '#AFE6ED'
        cursor = 0

        def until(frame, *animations):
            nonlocal cursor
            if animations:
                self.play(*animations, run_time=(frame-cursor)/60)
            else:
                self.wait((frame-cursor)/60)
            cursor = frame

        def tex(*parts, y, size=40, width=6.8):
            mob = MathTex(*parts, font_size=size, color=cream)
            if mob.width > width:
                mob.scale_to_fit_width(width)
            mob.set_stroke('#17212B', width=1.5, background=True)
            return mob.move_to(UP*y).to_edge(LEFT, buff=.36)

        # Preserve the exact preceding title and equation on the cut.
        art = np.array(Image.open(assets/'previous.png').convert('RGBA'))
        heading_pixels = art.copy()
        heading_pixels[104:] = 0
        equation_pixels = art.copy()
        equation_pixels[:104] = 0
        heading = ImageMobject(heading_pixels).set_height(config.frame_height)
        equation = ImageMobject(equation_pixels).set_height(config.frame_height)

        # A local, feathered backing keeps the orbit and the doorway visible.
        yy, xx = np.mgrid[:1080, :1920]
        smooth = lambda t: (t.clip(0,1)**2)*(3-2*t.clip(0,1))
        alpha = .83*(1-smooth((xx-780)/360))*(1-smooth((yy-300)/205))
        pixels = np.zeros((1080,1920,4), dtype=np.uint8)
        pixels[:,:,:3] = [12,20,30]
        pixels[:,:,3] = np.rint(255*alpha).astype(np.uint8)
        backing = ImageMobject(pixels).set_height(config.frame_height).set_z_index(-2)

        self.add(heading,equation)
        until(30, FadeIn(backing))
        until(612)

        radius = tex(r'R=1\,\mathrm{m}', y=1.72, size=40).set_color(blue)
        until(652, Write(radius))
        until(722)
        numeric = tex(r'E_0', '=',
                      r'-\frac{\pi(2.99792458\times10^8)^4\times 1}{2\times 6.67430\times10^{-11}}',
                      r'\,\mathrm{J}', y=2.65, size=42, width=7.0)
        numeric[2:].set_color(gold)
        until(790, FadeOut(equation), FadeIn(numeric))
        until(812)
        result = tex(r'E_0', '=', r'-1.9011\times10^{44}', r'\,\mathrm{J}',
                     y=2.65, size=46, width=7.0)
        result[2:].set_color(gold)
        until(866, TransformMatchingTex(numeric,result))
        until(892)
        rounded = tex(r'E_0', r'\approx', r'-2\times10^{44}', r'\,\mathrm{J}',
                      y=2.65, size=48, width=7.0)
        rounded[2:].set_color(gold)
        until(938, TransformMatchingTex(result,rounded))
        until(1595)
