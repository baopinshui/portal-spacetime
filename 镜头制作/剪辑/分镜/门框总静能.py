from pathlib import Path

from manim import *


class RimRestEnergy(Scene):
    def construct(self):
        assets = Path("tmp/rim-integral")
        frame = 0

        def until(end, *animations):
            nonlocal frame
            duration = (end-frame)/60
            if animations:
                self.play(*animations, run_time=duration)
            else:
                self.wait(duration)
            frame = end

        def upper_left(mob, y):
            return mob.move_to(UP*y).to_edge(LEFT, buff=.36)

        def formula(*tokens, y, size=42, width=6.1):
            mob = MathTex(*tokens, font_size=size, color="#FFF4D8")
            if mob.width > width:
                mob.scale_to_fit_width(width)
            mob.set_stroke("#17212B", width=1.5, background=True)
            return upper_left(mob,y)

        previous = ImageMobject(str(assets/"previous.png"))
        previous.set_height(config.frame_height)
        legend = ImageMobject(str(assets/"energy.png"))
        legend.set_width(config.frame_width*480/1920).to_corner(UR, buff=0)
        heading = upper_left(Text("门框的总静能", font="Microsoft YaHei",
                                  weight=MEDIUM, font_size=29, color="#FFD378"), 3.48)
        measure = formula(r"dV", "=", r"h\,b\,\rho\,d\theta\,d\beta\,d\varphi",
                          y=1.95,size=38)
        measure.set_color("#AFE6ED")
        energy = formula(r"E_0", "=", r"\int_{\mathcal V}\varepsilon\,dV", y=2.71)
        result = formula(r"E_0", "=", r"-\frac{c^4}{4G}",
                         r"\left(2\pi R+8a-3\pi h\right)", y=2.68,size=46)
        result[2:].set_color("#FFD378")
        self.add(previous)
        until(32, FadeOut(previous), FadeIn(heading))
        until(78, Write(energy), FadeIn(legend))
        until(118, FadeIn(measure, shift=UP*.07))
        until(289)
        until(357, TransformMatchingTex(energy,result), FadeOut(measure))
        until(807)
