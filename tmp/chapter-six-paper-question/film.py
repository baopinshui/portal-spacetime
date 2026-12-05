import shutil
import subprocess
import cv2
import imageio_ffmpeg
from prepare import cache, cuts, start, project

def encode(begin, count, dest):
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-y',
        '-framerate', '60', '-start_number', str(begin), '-i', str(cache / 'desk/f%04d.jpg'),
        '-frames:v', str(count), '-an', '-vf',
        'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
        '-c:v', 'libx264', '-threads', '6', '-preset', 'fast', '-crf', '15', '-pix_fmt', 'yuv420p',
        '-color_range', 'tv', '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709',
        '-g', '120', '-movflags', '+faststart', str(dest)], check=True)

if __name__ == '__main__':
    for a, b, name in cuts:
        stage = cache / name
        target = project / '视频' / name
        assert not target.exists(), target
        encode(a - start, b - a, stage)
        stream = cv2.VideoCapture(str(stage))
        assert [stream.get(i) for i in (7, 3, 4, 5)] == [b - a, 1920, 1080, 60]
        stream.release()
        shutil.copyfile(stage, target)
