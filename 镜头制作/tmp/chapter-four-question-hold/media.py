from pathlib import Path
import subprocess

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

work = Path(__file__).resolve().parent
media = work.parents[1] / "剪辑" / "视频"
source = media / "第四节_立柱正视与棋盘方块出射.mp4"
freeze = media / "第四节_三种出射_末帧定格.mp4"
question = media / "第四节_三种出射_白色问号.png"
ff = [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y"]
raw_opts = ["-pix_fmt", "yuv420p", "-f", "rawvideo", "pipe:1"]
raw = subprocess.check_output(ff + ["-i", str(source), "-vf", r"select=eq(n\,290)", "-frames:v", "1"] + raw_opts)
assert len(raw) == 1920 * 1080 * 3 // 2
encoder = subprocess.Popen(ff + ["-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-framerate", "60",
    "-colorspace", "bt709", "-color_range", "tv", "-i", "pipe:0", "-frames:v", "71",
    "-an", "-c:v", "libx264", "-preset", "fast", "-profile:v", "high", "-qp", "1",
    "-x264-params", "scenecut=0:keyint=120:bframes=0:colormatrix=bt709", "-movflags", "+faststart", str(freeze)], stdin=subprocess.PIPE)
with encoder.stdin:
    for i in range(71):
        encoder.stdin.write(raw)
assert encoder.wait() == 0
for n in (0,70):
    decoded = subprocess.check_output(ff + ["-i", str(freeze), "-vf", rf"select=eq(n\,{n})", "-frames:v", "1"] + raw_opts)
    mae = np.abs(np.frombuffer(raw, dtype=np.uint8).astype(np.int16) - np.frombuffer(decoded, dtype=np.uint8)).mean()
    print("frame", n, "mean YUV delta", mae)
    assert mae < 0.15

size = (1920, 1080)
font = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 196)
l,t,r,b = font.getbbox("?")
xy = (round(960-(l+r)/2), round(210-(t+b)/2))
ink = Image.new("L", size)
ImageDraw.Draw(ink).text(xy, "?", font=font, fill=255)
shadow = Image.new("L", size)
ImageDraw.Draw(shadow).text((xy[0]+2,xy[1]+5), "?", font=font, fill=128, stroke_width=2, stroke_fill=128)
base = Image.new("RGBA", size)
base.putalpha(shadow.filter(ImageFilter.GaussianBlur(5)))
white = Image.new("RGBA", size, "white")
white.putalpha(ink)
Image.alpha_composite(base, white).save(question)
print("White glyph bounds", ink.getbbox())
