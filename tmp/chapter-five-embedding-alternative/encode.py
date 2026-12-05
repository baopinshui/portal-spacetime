from pathlib import Path
import os
import subprocess
import tempfile
import cv2
import imageio_ffmpeg

d = Path(__file__).resolve().parent
frames = d / "delivery"
assert sorted(p.name for p in frames.glob("f[0-9][0-9][0-9][0-9].jpg")) == [f"f{i:04d}.jpg" for i in range(1333)]
clips = [(0, 200, '第五节_桌面推入与两种嵌入构造打叉'), (200, 330, '第五节_周期双门与问号'), (530, 395, '第五节_双门周期运动与绕转'), (925, 408, '第五节_抛开嵌入与双门持续运动')]
import sys
for first, length, title in (clips[:2] if '--opening' in sys.argv else clips[2:]):
    target = Path("剪辑/视频") / (title + ".mp4")
    assert not target.exists(), target
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".staged.mp4", delete=False) as tmp:
        stage = Path(tmp.name)
    try:
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
            "-framerate", "60", "-start_number", str(first), "-i", str(frames / "f%04d.jpg"),
            "-frames:v", str(length), "-an", "-vf", "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1",
            "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-g", "120", "-movflags", "+faststart", str(stage)], check=True)
        cap = cv2.VideoCapture(str(stage))
        actual = [int(cap.get(t)) for t in (cv2.CAP_PROP_FRAME_COUNT, cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT, cv2.CAP_PROP_FPS)]
        cap.release()
        assert actual == [length, 1920, 1080, 60], actual
        os.replace(stage, target)
        print(title, actual)
    finally:
        if stage.exists():
            stage.unlink()
