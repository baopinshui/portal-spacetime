from pathlib import Path
import subprocess
from PIL import Image, ImageFilter

work = Path(__file__).resolve().parent
media = Path("剪辑/视频/第四节_重提原题_双门慢镜背景与快退.mp4")
ffmpeg = "D:/Flowframes/FlowframesData/pkgs/av/ffmpeg.exe"

def ease(frame, begin, end):
    t = max(0, min(1, (frame - begin) / (end - begin)))
    return t*t*(3 - 2*t)

def frame_in(folder, index):
    source = work.parent / ("question-clock-rewind" if index >= 624 else "question-clock-return")
    with Image.open(source / folder / f"f{index:04}.jpg") as src:
        return src.convert("RGB")

encode = subprocess.Popen([
    ffmpeg, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
    "-s", "1920x1080", "-r", "60", "-i", "-", "-an",
    "-vf", "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-threads", "6",
    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    "-movflags", "+faststart", str(work / "return-head.mp4")
], stdin=subprocess.PIPE)
try:
    for j in range(461):
        swap = ease(j, 146, 256)
        blur = ease(j, 8, 83) * (1 - ease(j, 438, 489))
        if swap < 1:
            with Image.open(work / "slow-frames" / f"f{1263+j:04}.jpg") as src:
                desk = src.convert("RGB")
            im = desk
        if swap > 0:
            scene = frame_in("delivery", j)
            im = scene if swap == 1 else Image.blend(desk, scene, swap)
        if blur > 0:
            im = im.filter(ImageFilter.GaussianBlur(13 * blur))
            im = im.point([round(x*(1-.37*blur)) for x in range(256)] * 3)
        encode.stdin.write(im.tobytes())
finally:
    encode.stdin.close()
    code = encode.wait()
if code:
    raise RuntimeError(f"ffmpeg exited with {code}")
if media.exists():
    raise FileExistsError(media)
listing=work/'return.ffconcat'
listing.write_text("ffconcat version 1.0\nfile return-head.mp4\nduration 7.683333333\nfile return-tail.mp4\n",encoding='ascii')
subprocess.run([ffmpeg,'-v','error','-n','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(media)],check=True)




