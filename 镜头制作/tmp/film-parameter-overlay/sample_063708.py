from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from make import clips, grouped_lines, p, pixels, state


def unlabelled_still():
    still = Image.open(Path("D:/类空观者/传送门.00_06_37_08.Still001.png")).convert("RGB")
    rgb = np.array(still)
    n = (6 * 60 + 37) * 60 + 8
    index = next(i for i, clip in enumerate(clips) if clip["a"] <= n < clip["b"])
    clip = clips[index]
    local = n - clip["a"]
    video = cv2.VideoCapture(clip["path"])
    video.set(cv2.CAP_PROP_POS_FRAMES, clip["ip"] + local)
    ok, image = video.read()
    video.release()
    if not ok or image.shape != rgb.shape:
        raise ValueError("Cannot read the matching clean frame")

    # Only replace old lettering. Match Premiere's decoded sky colours using
    # adjacent clean pixels from the same frame before compositing the new HUD.
    area = np.s_[140:295, :330]
    src = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)[area]
    dst = rgb[area]
    difference = np.max(np.abs(dst.astype(int) - src.astype(int)), axis=2)
    ink = cv2.dilate((difference > 8).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    for color in np.unique(src[ink], axis=0):
        same = (src == color).all(axis=2)
        nearby = same & ~ink
        if not nearby.any():
            nearby = ~ink & (np.max(np.abs(src.astype(int) - color.astype(int)), axis=2) <= 4)
        correction = np.median((dst.astype(int) - src.astype(int))[nearby], axis=0)
        dst[same & ink] = np.clip(color + correction, 0, 255).round().astype(np.uint8)
    return Image.fromarray(rgb).convert("RGBA"), state(index, local)[0][-1]


def save(base, rows, suffix):
    white = [(key, dy, line, 0) for key, dy, line in rows]
    layer = pixels([("main", 0, 0, 0, 960, 255, None, white)], (0, 0, 1920, 1080))
    bounds = layer.getchannel("A").getbbox()
    assert bounds[2] < 960 and bounds[3] < 950
    name = p / f"参数字号1.8倍_063708_{suffix}.png"
    Image.alpha_composite(base, layer).convert("RGB").save(name)
    print(name, bounds)


if __name__ == "__main__":
    base, actual = unlabelled_still()
    save(base, actual, "实帧")
    groups = [
        ["光速：299792458 m/s", "相机四速：跟随实际位移", "频移：开", "光路：零测地线"],
        ["门对：R=2 m", "a=0.09 m  h≈0.0573 m"],
        ["方块：连续介质（钢）", "密度 ρ：7850 kg/m³", "杨氏模量 E：210 GPa", "剪切模量 μ：80.8 GPa",
         "体积模量 K：175 GPa", "屈服强度 σᵧ：235 MPa", "硬化模量 H：1 GPa", "损伤起始应变 ε₀：12%",
         "断裂能 G𝒇：50 kJ/m²"],
        ["门绕距门心 3 m 的轴翻转，", "同时绕门面法向滚转", "ω翻 ≈ 0.067 rad/s", "ω滚 ≈ 0.125 rad/s"],
    ]
    save(base, grouped_lines(*(list(enumerate(group)) for group in groups)), "最长排版")
