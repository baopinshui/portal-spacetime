import json, subprocess, sys
from pathlib import Path
import cv2, imageio_ffmpeg
w=Path(__file__).resolve().parent
base=w.parents[1]/'剪辑/视频'
rows=[(108197,108244,'第七节_原俯冲切入与升格'),(108244,108347,'第七节_断面标题近景'),(108347,108584,'第七节_飞远后回望门面')]
edits=[[a,b,name+'.mp4',name+'_棱锥碎屑.mp4'] for a,b,name in rows]
(w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
for j in map(int,sys.argv[1:]):
    a,b,old,new=edits[j];count=b-a
    for i in range(a-107400,b-107400):
        assert (w/'native'/f'f{i:04}.png').is_file(),i
    out=w/new
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-start_number',str(a-107400),'-i',str(w/'native/f%04d.png'),'-frames:v',str(count),'-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1','-an','-c:v','libx264','-pix_fmt','yuv420p','-threads','8','-preset','fast','-crf','15','-g','120','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(out)],check=True)
    cap=cv2.VideoCapture(str(out)); assert [cap.get(n) for n in [7,5,3,4]]==[count,60,1920,1080];cap.release()
    assert not (base/new).exists();out.rename(base/new);print(new,count,flush=True)
