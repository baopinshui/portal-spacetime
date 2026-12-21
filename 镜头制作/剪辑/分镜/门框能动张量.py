from manim import *

# The 1920 x 374 transparent strip is composited at the top of a 1080p shot.
# Keep every line within the central 64% of the picture (about 1220 pixels).
IVORY = "#FFF4D8"
TOP, LOWER = UP*.68, DOWN*.32

def tex(*parts, size=43):
    return MathTex(*parts, font_size=size, color=IVORY)

def words(value, size=33, color=IVORY):
    return Text(value, font="Microsoft YaHei", weight=MEDIUM, font_size=size, color=color)

def fit(mob, anchor):
    if mob.width > 8.98:
        mob.scale_to_fit_width(8.98)
    return mob.move_to(anchor)

def row(*parts, gap=.20):
    return VGroup(*parts).arrange(RIGHT,buff=gap)

class PortalStress(Scene):
    def construct(self):
        frame=0
        def to(end,*animations):
            nonlocal frame
            if animations:
                self.play(*animations,run_time=(end-frame)/60)
            else:
                self.wait((end-frame)/60,frozen_frame=False)
            frame=end

        ein,ric,tr=r"G_{\mu\nu}",r"R_{\mu\nu}",r"-\tfrac12 Rg_{\mu\nu}"
        T=r"T_{\mu\nu}"
        coupling,inv=r"\frac{8\pi G_3}{c^4}",r"\frac{c^4}{8\pi G_3}"
        field=fit(tex(ein,"=",coupling,T),TOP)
        expanded=fit(tex(ric,tr,"=",coupling,T),TOP)
        solved=fit(tex(T,"=",inv,r"\big(",ric,tr,r"\big)"),TOP)
        to(49);to(77,FadeIn(field,shift=UP*.09));to(104)
        to(137,TransformMatchingTex(field,expanded,key_map={ein:ric}));to(159)
        to(199,TransformMatchingTex(expanded,solved,path_arc=.17))
        metric=fit(tex(r"ds^2=-c^2dt^2+du^2+",r"f(u)^2",r"dv^2"),LOWER)
        to(228,Write(metric));to(249)
        obs=r"T_{\hat\mu\hat\nu}"
        diag=fit(tex(obs,"=",inv,r"\operatorname{diag}\!\left(-\frac{f''(u)}{f(u)},\,0,\,0\right)"),TOP)
        to(288,TransformMatchingTex(solved,diag,transform_mismatches=True));to(309)

        face_name=words("门面")
        face_f=tex(r"u=h\theta,\quad v=x,\quad",r"f=1")
        face=fit(row(face_name,face_f),LOWER)
        to(336,ReplacementTransform(metric,face_f),FadeIn(face_name))
        zero=tex(r"f''=0",r"\quad\Longrightarrow\quad",obs,"=0")
        flat=fit(row(words("门面"),zero,words("真空")),LOWER)
        to(363,ReplacementTransform(face_name,flat[0]),TransformMatchingTex(face_f,zero,transform_mismatches=True),FadeIn(flat[2]))
        to(412)
        rim_f=tex(r"u=h\theta,\quad v=\beta,\quad",r"f=a-h\cos\theta")
        rim=fit(row(words("门框"),rim_f),LOWER)
        to(441,FadeOut(flat,shift=UP*.06),FadeIn(rim,shift=UP*.06))
        to(468)
        K=tex(r"K=-\frac{f''}{f}","=",r"-\frac{\cos\theta}{h(a-h\cos\theta)}")
        Krow=fit(row(words("门框"),K),LOWER)
        to(506,ReplacementTransform(rim[0],Krow[0]),TransformMatchingTex(rim_f,K,transform_mismatches=True))
        to(548)
        result=fit(tex(obs,"=",inv,r"\operatorname{diag}(K,0,0)"),TOP)
        stats=fit(row(words("门框"),tex(r"\varepsilon=\frac{c^4 K}{8\pi G_3}<0,\qquad p_1=p_2=0",size=42)),LOWER)
        to(586,TransformMatchingTex(diag,result),FadeOut(Krow),FadeIn(stats,shift=UP*.07))
        to(725)
        to(766,FadeOut(result),FadeOut(stats))
        to(1067)
