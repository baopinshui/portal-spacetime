"""第三节。序列 28319 帧起，29722 帧收束，下一句保留顶端结果。"""
from manim import *


CREAM = "#FFF4D8"
GOLD = "#FFD378"
BLUE = "#AFE6ED"


def math_line(*tokens, y, size=45, color=CREAM):
    line = MathTex(*tokens, font_size=size, color=color)
    if line.width > 12.65:
        line.scale_to_fit_width(12.65)
    return line.move_to(UP * y)


def caption(text, y):
    return Text(text, font="Microsoft YaHei", weight=MEDIUM,
                font_size=29, color=GOLD).move_to(UP * y)


class RimStress3D(Scene):
    def construct(self):
        cursor = 0

        def until(frame, *animations):
            nonlocal cursor
            duration = (frame - cursor) / 60
            if animations:
                self.play(*animations, run_time=duration)
            else:
                self.wait(duration)
            cursor = frame

        shade = FullScreenRectangle(stroke_width=0, fill_color=BLACK,
                                    fill_opacity=0.68).set_z_index(-10)
        # The orbit carries bright checkerboards behind the equations near the horizon.
        # Keep the extra shading above the gate, with a continuous falloff.
        u = np.clip((np.linspace(0, 1, 1080) - 0.32) / 0.33, 0, 1)
        pixels = np.zeros((1080, 4, 4), dtype=np.uint8)
        pixels[:, :, 3] = (171 * (1 - u*u*(3-2*u)))[:, None].astype(np.uint8)
        upper_shade = ImageMobject(pixels).stretch_to_fit_height(config.frame_height)
        upper_shade.stretch_to_fit_width(config.frame_width).set_z_index(-9)
        title = caption("门框的时空度规", 2.92)
        metric = math_line(r"ds^2", "=", r"-c^2dt^2", "+", r"h^2d\theta^2",
                           "+", r"b^2d\beta^2", "+", r"\rho^2d\varphi^2", y=2.03)
        radii = math_line(r"b=a-h\cos\theta,", r"\qquad",
                          r"\rho=R+b\cos\beta", y=1.10, size=41, color=BLUE)
        until(39, FadeIn(shade), FadeIn(upper_shade), FadeIn(title))
        until(100, Write(metric))
        until(147, FadeIn(radii, shift=UP * 0.10))
        until(243)

        tensor, ein = r"T_{\mu\nu}", r"G_{\mu\nu}"
        kap = r"\kappa"
        field = math_line(ein, "=", kap, tensor, y=2.12, size=53)
        expanded = math_line(kap, tensor, "=", r"R_{\mu\nu}",
                             r"-\tfrac12", r"\mathcal R", r"g_{\mu\nu}", y=2.12, size=52)
        coupling = math_line(r"\kappa=\frac{8\pi G}{c^4}", y=0.87, color=BLUE)
        until(292, FadeOut(title), FadeOut(metric), FadeOut(radii),
              FadeIn(field), FadeIn(coupling))
        until(357)
        until(425, TransformMatchingTex(field, expanded, path_arc=0.12))
        ricci = math_line(r"R_{\hat 0\hat 0}=0,", r"\qquad",
                          r"\mathcal R=2(K_{12}+K_{23}+K_{31})", y=1.10)
        until(485, FadeOut(coupling), FadeIn(ricci))
        until(568)

        gauss = math_line(r"K_{ij}", "=", r"k_i k_j", y=2.30, size=55)
        comparison = caption("从二维的高斯曲率，到三个主方向的截面曲率", 3.18)
        ricci_space = math_line(r"R_{\hat i\hat i}=K_{ij}+K_{i\ell},", r"\quad",
                                r"\{i,j,\ell\}=\{1,2,3\}", y=0.26, size=40)
        until(631, FadeOut(expanded), FadeIn(comparison), Write(gauss))
        until(683, FadeIn(ricci_space))
        until(759)

        regular = caption("光滑门框上的三个主曲率", 3.15)
        curvatures = math_line(r"k_\theta=\frac1h,", r"\qquad",
                               r"k_\beta=-\frac{\cos\theta}{b},", r"\qquad",
                               r"k_\varphi=-\frac{\cos\theta\cos\beta}{\rho}",
                               y=2.10, size=47, color=BLUE)
        spatial = math_line(r"(1,2,3)=(\theta,\beta,\varphi)", y=0.23, size=37)
        until(815, FadeOut(comparison), FadeOut(ricci), FadeOut(ricci_space),
              FadeOut(gauss), FadeIn(regular))
        until(934, Write(curvatures))
        until(980, FadeIn(radii), FadeIn(spatial))
        until(1088)

        diag = math_line(r"T_{\hat\mu\hat\nu}", "=", r"\operatorname{diag}",
                         r"(\varepsilon,\,p_\theta,\,p_\beta,\,p_\varphi)", y=1.86, size=48)
        energy = math_line(r"\kappa\varepsilon", "=",
                           r"k_\theta k_\beta+k_\beta k_\varphi+k_\varphi k_\theta",
                           y=0.97, size=43, color=GOLD)
        pressure = math_line(r"\kappa(p_\theta,p_\beta,p_\varphi)", "=",
                             r"-(k_\beta k_\varphi,\,k_\varphi k_\theta,\,k_\theta k_\beta)",
                             y=0.12, size=43)
        until(1149, FadeOut(regular), FadeOut(radii), FadeOut(spatial),
              curvatures.animate.scale(0.78).move_to(UP * 2.99))
        until(1221, Write(diag))
        until(1277, Write(energy))
        until(1340, Write(pressure))
        # Clear the orbiting gate before the shot boundary. Each row stays
        # left-aligned even though its original width is different.
        moves = []
        for line, y in zip((curvatures, diag, energy, pressure),
                           (3.48, 2.93, 2.39, 1.85)):
            target = line.copy().scale(0.78)
            target.move_to([0,y,0]).to_edge(LEFT,buff=0.30)
            target.set_stroke("#14212A",width=2.8,background=True)
            moves.append(Transform(line,target))
        until(1392, *moves, FadeOut(shade), FadeOut(upper_shade))
        until(1413)

        legend_x = 5.38
        def situate(mob, y):
            return mob.move_to([legend_x, y, 0])

        from matplotlib import colormaps
        lut = np.uint8(colormaps["jet"](np.linspace(0,1,256))*255)
        strip = ImageMobject(np.repeat(lut[None,:,:],8,axis=0))
        strip.stretch_to_fit_width(2.12).stretch_to_fit_height(.13)
        etitle = situate(caption("静能密度",0),3.47)
        relative = situate(math_line(r"|\varepsilon|\,/\,|\varepsilon|_{\max}",y=0,size=34),2.94)
        bar = situate(strip,2.52)
        low = MathTex("0",font_size=29).move_to(bar.get_left()+DOWN*.23)
        high = MathTex("1",font_size=29).move_to(bar.get_right()+DOWN*.23)
        energy_key = Group(etitle,relative,bar,low,high)
        ptitle = situate(caption("主压强",0),3.47)
        components = MathTex(r"-p_\theta",r"\quad",r"p_\beta",r"\quad",r"p_\varphi",font_size=42)
        for i,color in ((0,"#FF7476"),(2,"#70EC89"),(4,"#78ADFF")):
            components[i].set_color(color)
        situate(components,2.93)
        note = situate(Text("分别归一化",font="Microsoft YaHei",
                            font_size=22,color=CREAM),2.43)
        pressure_key = Group(ptitle,components,note)
        until(1457, FadeIn(energy_key))
        until(1570)
        until(1606, FadeOut(energy_key), FadeIn(pressure_key))
        until(1758)
