from pathlib import Path
import subprocess
import sys

import cv2
import imageio_ffmpeg
w=Path(__file__).resolve().parent
root=w.parents[1]
start=78874
cuts=[(0, 187, '第六节_轴线机位_A门前等待'), (187, 543, '第六节_轴线机位_由分屏展开'), (543, 782, '第六节_轴线机位_受门扫入'), (782, 1072, '第六节_轴线机位_门内减速'), (1072, 1396, '第六节_轴线机位_继续自由飞行')]
if __name__=='__main__':
 for a,b,name in cuts:
    if len(sys.argv)>1 and str(a) not in sys.argv[1:]:continue
    out=root/'剪辑/视频'/(name+'.mp4')
    stage=w/(name+'.mp4')
    assert not out.exists(),out
    for k in range(a,b):assert (w/'cache'/'delivery'/f'f{k:04d}.jpg').stat().st_size>1000,k
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-start_number',str(a),'-i',str(w/'cache'/'delivery'/'f%04d.jpg'),'-frames:v',str(b-a),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','6','-preset','fast','-crf','15','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-g','120','-movflags','+faststart',str(stage)],check=True)
    v=cv2.VideoCapture(str(stage))
    specs=[v.get(i) for i in (cv2.CAP_PROP_FRAME_COUNT,cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT,cv2.CAP_PROP_FPS)]
    v.release()
    assert specs==[b-a,1920,1080,60],specs
    stage.rename(out)
    print(name,specs,flush=True)
