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
cuts=[(82036,82320,'第六节_静态回撤转向A门再起飞','第六节_回撤起飞与入A前减速播放'),
      (82320,82707,'第六节_面向A门入射与B门自由出射','第六节_放慢穿越通道与B门出射')]
proof=cache/'proof';proof.mkdir(exist_ok=True)
offsets=[10,123,224,269,276,283,284,292,318,360,411,447,448,464,471,515,564,604,605,606,668,670]
jsx=(previous/'proof.jsx').read_text('utf-8-sig')
jsx=re.sub(r'var frames=\[.*?\]','var frames='+json.dumps([82036+i for i in offsets]),jsx)
(w/'proof.jsx').write_text(jsx.replace(previous.as_posix(),proof.as_posix()),'utf-8-sig')
(w/'edits.json').write_text(json.dumps([[a,b,o+'.mp4',n+'.mp4'] for a,b,o,n in cuts],ensure_ascii=False),'utf8')

if __name__=='__main__':
    if '--prepare' in sys.argv:sys.exit()
    original=Path((w.parent/'chapter-six-static-return/cachedir.txt').read_text('utf8'))/'cache/full'
    for k in range(671):
        f=cache/'cache/full'/f'f{1504+k:04}.jpg'
        if k<270 or k>=605:
            src=original/f'f{1504+k-(200 if k>=605 else 0):04}.jpg'
            if not f.exists():__import__('os').link(src,f)
        assert f.stat().st_size>1000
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
