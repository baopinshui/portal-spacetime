from manim import *
import numpy as np

config.background_color = "#000000"

class Relativity(Scene):
    def construct(self):
        title = Text("广义相对论", font="Microsoft YaHei", weight=BOLD,
                     font_size=68, color="#F5F4ED").move_to(UP * 2.35)
        field = MathTex(r"G_{\mu\nu}", "=", r"\frac{8\pi G}{c^4}", r"T_{\mu\nu}",
                        font_size=74).move_to(UP * 0.63)
        expanded = MathTex(r"R_{\mu\nu}", "-", r"\tfrac12", "R", r"g_{\mu\nu}",
                           font_size=74, color="#AEE7ED")
        expanded.align_to(field[0], RIGHT).align_to(field[0], DOWN)

        geo = MathTex(r"\frac{d^2x^\mu}{d\tau^2}", "+", r"\Gamma^\mu_{\alpha\beta}",
                      r"\frac{dx^\alpha}{d\tau}", r"\frac{dx^\beta}{d\tau}", "=", "0",
                      font_size=70).move_to(DOWN * 1.25)
        title.scale_to_fit_width(4.16).move_to(UP * 2.37)
        VGroup(field, expanded, geo).set_color("#FFDA52")
        full_field = VGroup(expanded, *field[1:])
        field_layout = VGroup(field, expanded)
        field_layout.scale(1.18 / full_field.height)
        field_layout.shift(UP * 0.62 - full_field.get_center())
        field_offset = field.get_center()[0]
        field.shift(LEFT * field_offset)
        expanded_x = [part.get_x() for part in expanded[1:]]
        geo.scale_to_fit_height(1.39).move_to(DOWN * 1.31)

        def ease(v):
            v = np.clip(v, 0, 1)
            return v*v*(3-2*v)
        def emit(group, start, length):
            positions = [part.get_center().copy() for part in group]
            radius = max(abs(pos[0]) for pos in positions)
            for part, pos in zip(group, positions):
                delay = 0.50*(1-abs(pos[0])/radius)
                def motion(m, frame, pos=pos, delay=delay):
                    u = ((frame-start)/length-delay)/(1-delay)
                    m.set_x(pos[0]*ease(u)).set_opacity(ease(u*6))
                movers.append((part, motion))
        movers = []
        emit(field, 19, 66)
        emit(geo, 163, 81)
        base = expanded[0].get_center().copy()
        origin = field[0].get_center().copy()
        self.add(title, field, expanded, geo)
        def update(_, alpha):
            f = alpha*326
            title.set_opacity(ease(f/16))
            for part, motion in movers:
                motion(part, f)
            if f >= 98:
                t = ease((f-98)/47)
                for part in field[1:]:
                    part.shift(RIGHT * field_offset * t)
                place = origin+(base-origin)*t
                field[0].move_to(place).set_opacity(1-ease((f-98)/23))
                expanded[0].move_to(place).set_opacity(ease((f-98)/23))
            else:
                expanded[0].set_opacity(0)
            for i, part in enumerate(expanded[1:]):
                part.set_x(expanded_x[i] - field_offset * (1-ease((f-98)/47)))
                part.set_opacity(ease((f-105-6*i)/24))
        self.play(UpdateFromAlphaFunc(title, update), run_time=326/60, rate_func=linear)


