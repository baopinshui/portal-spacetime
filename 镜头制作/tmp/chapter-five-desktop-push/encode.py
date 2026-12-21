from pathlib import Path
import subprocess
import cv2
import imageio_ffmpeg
import numpy as np

work = Path(__file__).resolve().parent
frames = work / 'delivery'
output = work.parents[1] / '剪辑/视频/第五节_双门随绿板桌面从右侧推入.mp4'
stage = work / 'push.staged.mp4'
begin, end, push = 74529, 74765, 52

def ease(u):
    t = min(1, max(0, u))
    return t**3 * (10-15*t+6*t*t)

def read(stem, k):
    image = cv2.imdecode(np.fromfile(frames/f'{stem}{k:04}.jpg', np.uint8), cv2.IMREAD_COLOR)
    assert image.shape == (1080,1920,3)
    return image

def composite(k):
    desk = read('pair', k)
    if k >= push:
        return desk
    previous = read('gate', k)
    travel = round(1920*ease(k/push))
    if not travel:
        return previous
    if travel == 1920:
        return desk
    edge = 1920-travel
    frame = np.concatenate((previous[:,travel:],desk[:,:travel]), axis=1)
    strength = ease(travel/55) * ease(edge/55)
    strip = frame[:,max(0,edge-2):min(1920,edge+2)]
    strip[:] = np.rint(strip*(1-strength)+255*strength)
    return frame

def encode():
    assert not output.exists()
    count = end-begin
    args = [imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner','-loglevel','error','-y',
            '-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-framerate','60','-i','pipe:0',
            '-frames:v',str(count),'-an','-vf','scale=out_color_matrix=bt709:out_range=tv,setsar=1',
            '-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-g','120',
            '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
            '-movflags','+faststart',str(stage)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as process:
        for k in range(count):
            process.stdin.write(composite(k).tobytes())
        process.stdin.close()
        if process.wait() != 0:
            raise RuntimeError('编码失败')
    cap = cv2.VideoCapture(str(stage))
    props = [cv2.CAP_PROP_FRAME_COUNT, cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT, cv2.CAP_PROP_FPS]
    assert [round(cap.get(p)) for p in props] == [count,1920,1080,60]
    cap.release()
    stage.rename(output)

if __name__ == '__main__':
    encode()
