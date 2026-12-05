from pathlib import Path
import os
import subprocess
import tempfile
import cv2
import imageio_ffmpeg

d = Path(__file__).resolve().parent
frames = d / "delivery"
clips = [(199, 213, '第五节_外部系中的门运动参数_大字暗边_含平动加速度'), (412, 291, '第五节_划去运动历史与加速度提示_右下提示_含平动加速度'), (703, 264, '第五节_移除右下提示与双门对称_含平动加速度'), (967, 252, '第五节_构建非惯性门与度规_含平动加速度'), (1219, 239, '第五节_待定的度规函数_同行问号_含平动加速度'), (1458, 265, '第五节_二维门嵌入面重现与桌前绕转_含平动加速度')]
for first, length, title in clips:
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
