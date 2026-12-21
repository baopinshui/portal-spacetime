from pathlib import Path
import json
import re
import shutil
import subprocess
import sys

import cv2
import imageio_ffmpeg

w=Path(__file__).resolve().parent
cache=Path((w/'cachedir.txt').read_text('utf8'))
project=w.parents[1]/'剪辑'
previous=w.parent/'chapter-six-axis-flight'
cuts=[(82036,82320,'第六节_从B门内回撤再低速入A','第六节_静态回撤转向A门再起飞'),
      (82320,82507,'第六节_低速穿门从B出射','第六节_面向A门入射与B门自由出射')]
proof=cache/'proof';proof.mkdir(exist_ok=True)
offsets=[-1,0,30,64,82,100,113,123,124,140,175,225,283,284,285,286,330,331,359,470]
jsx=(previous/'proof.jsx').read_text('utf-8-sig')
jsx=re.sub(r'var frames=\[.*?\]','var frames='+json.dumps([82036+i for i in offsets]),jsx)
(w/'proof.jsx').write_text(jsx.replace(previous.as_posix(),proof.as_posix()),'utf-8-sig')
(w/'edits.json').write_text(json.dumps([[a,b,o+'.mp4',n+'.mp4'] for a,b,o,n in cuts],ensure_ascii=False),'utf8')
(w/'relink.jsx').write_text((previous/'relink.jsx').read_text('utf-8-sig').replace(previous.name,w.name),'utf-8-sig')
if __name__=='__main__':
    if '--prepare' in sys.argv:sys.exit()
    for a,b,old,name in cuts:
        stage=cache/(name+'.mp4')
        dest=project/'视频'/stage.name
        assert not dest.exists()
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y',
                        '-framerate','60','-start_number',str(a-80532),'-i',str(cache/'cache/full/f%04d.jpg'),
                        '-frames:v',str(b-a),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
                        '-c:v','libx264','-threads','6','-preset','fast','-crf','15','-pix_fmt','yuv420p',
                        '-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
                        '-g','120','-movflags','+faststart',str(stage)],check=True)
        video=cv2.VideoCapture(str(stage))
        assert [video.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60]
        video.release()
        shutil.copyfile(stage,dest);print(name,b-a,flush=True)
