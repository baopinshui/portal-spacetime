import json
from pathlib import Path

from manim import *
from PIL import Image


class ThinGateEnergy(Scene):
    def construct(self):
        assets = Path("tmp/rim-limit")
        shapes = json.loads((assets/"shape.json").read_text("utf8"))
        cream, gold, blue = "#FFF4D8", "#FFD378", "#AFE6ED"
        art = np.array(Image.open(assets/"head-legend.png"))
        def plate(x0,x1):
            pixels = np.zeros_like(art)
            pixels[:,x0:x1] = art[:,x0:x1]
            return ImageMobject(pixels).set_height(config.frame_height)
        head, legend = plate(0,1440), plate(1440,1920)

        yy, xx = np.mgrid[:1080, :1920]
        smooth = lambda t: (t.clip(0,1)**2)*(3-2*t.clip(0,1))
        alpha = .83*(1-smooth((xx-1240)/360))*(1-smooth((yy-300)/205))
        narrow_alpha = .83*(1-smooth((xx-780)/360))*(1-smooth((yy-300)/205))
        pixels = np.zeros((1080,1920,4), dtype=np.uint8)
        pixels[:,:,:3] = [12,20,30]
        pixels[:,:,3] = np.rint(255*alpha).astype(np.uint8)
        backing = ImageMobject(pixels).set_height(config.frame_height).set_z_index(-2)
        backing.set_opacity(0)

        def narrow_backing(mob, progress):
            mob.pixel_array[:,:,3] = np.rint(255*((1-progress)*alpha+progress*narrow_alpha)).astype(np.uint8)

        def tex(*parts):
            m = MathTex(*parts,font_size=46,color=cream)
            return m.set_stroke("#17212B",width=1.5,background=True)

        common = (r"E_0", "=", r"-\frac{c^4}{4G}")
        original = tex(*common,r"\left(2\pi R+8a-3\pi h\right)")
        if original.width>6.1:
            original.scale_to_fit_width(6.1)
        original.move_to(UP*2.68).to_edge(LEFT,buff=.36)
        original[2:].set_color(gold)

        def align(m):
            m.scale(original[0].height/m[0].height)
            m.shift(original[0].get_center()-m[0].get_center())
            m[2:].set_color(gold)
            return m

        numeric = align(tex(*common,"(",r"2\pi R",r"+8\cdot","0.300",
                            r"-3\pi\cdot","0.120",")"))
        slots = (numeric[6],numeric[8])
        labels = VGroup()
        for slot,name in zip(slots,("a","h")):
            slot.set_color(blue)
            labels.add(MathTex(name,font_size=27,color=blue).next_to(slot,DOWN,buff=.064))
        glyphs = tex("0123456789")[0]
        glyphs.scale(slots[0][0].height/glyphs[0].height).set_color(blue)
        anchors = [[glyph.get_center().copy() for glyph in slot] for slot in slots]
        last = [None,None]
        def update_backing(_, alpha):
            frame = 40+round(220*alpha)
            # Match the scene's 24-frame exposure recovery, ending at frame 260.
            t = np.clip((frame-236)/24,0,1)
            backing.set_opacity(t*t*t*(10+t*(-15+6*t)))

        def update_numbers(_, alpha):
            frame = 40+round(220*alpha)
            shape = shapes[frame]
            for i,name in enumerate(("a","h")):
                digits = format(shape[name],".3f")
                if digits==last[i]:
                    continue
                for j,char in enumerate(digits):
                    if char!="." and (last[i] is None or char!=last[i][j]):
                        slots[i][j].become(glyphs[int(char)].copy().move_to(anchors[i][j]))
                last[i]=digits

        inner = original[3]
        assert len(inner)==12 and all(len(slot)==5 for slot in slots)
        self.add(backing,head,legend,original)
        self.wait(6/60)
        self.play(ReplacementTransform(inner[:4],numeric[3:5]),
                  ReplacementTransform(inner[4:7],numeric[5:7]),
                  ReplacementTransform(inner[7:11],numeric[7:9]),
                  ReplacementTransform(inner[11],numeric[9]),FadeIn(labels),
                  run_time=34/60)
        self.clear()
        self.add(backing,head,legend,numeric,labels)
        self.play(UpdateFromAlphaFunc(numeric,update_numbers,rate_func=linear),
                  UpdateFromAlphaFunc(backing,update_backing,rate_func=linear),
                  run_time=220/60,rate_func=linear)
        update_numbers(numeric,1)
        update_backing(backing,1)
        self.wait(10/60)
        remaining = align(tex(*common,"(",r"2\pi R",")"))
        self.play(FadeOut(numeric[5:9]),FadeOut(labels),FadeOut(legend),
                  Transform(numeric[9],remaining[5]),run_time=32/60)
        self.clear()
        self.add(backing,head,remaining)
        simple = align(tex("E_0","=",r"-\frac{\pi c^4 R}{2G}"))
        self.play(ReplacementTransform(remaining[2:],simple[2]),
                  UpdateFromAlphaFunc(backing,narrow_backing),run_time=39/60)
        self.wait((len(shapes)-341)/60)
