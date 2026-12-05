from pathlib import Path
import json,os,re,shutil,subprocess
from PIL import Image
import cv2,imageio_ffmpeg

w=Path(__file__).resolve().parent;c=Path((w/'cachedir.txt').read_text('utf8'));project=w.parents[1]/'剪辑'
cuts=[(82707,82746,'第六节_纸面回场_偏轴入射'),(82746,83102,'第六节_上门偏轴水平入射'),(83102,83367,'第六节_偏轴出蓝门与速度对照')]
out=c/'composite';out.mkdir(exist_ok=True)
proof=c/'program';proof.mkdir(exist_ok=True)
checks=[0,12,24,41,72,129,175,200,216,222,228,252,305,394,395,488,560,659]

def prepare():
    prev=w.parent/'chapter-six-axis-flight'
    originalNames=['第六节_回到桌面纸上的双门', '第六节_纸上相机相对转轴的入射速度', '第六节_纸上相机相对蓝门的出射速度']
    edits=[[a,b,originalNames[i]+'.mp4',n+'.mp4'] for i,(a,b,n) in enumerate(cuts)]
    (w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
    (w/'relink.jsx').write_text((prev/'relink.jsx').read_text('utf-8-sig').replace(prev.name,w.name),'utf-8-sig')
    prev=w.parent/'chapter-six-axis-flight';s=(prev/'proof.jsx').read_text('utf-8-sig')
    s=re.sub(r'var frames=\[.*?\]','var frames='+json.dumps([82707+i for i in checks]),s)
    (w/'proof.jsx').write_text(s.replace(prev.as_posix(),proof.as_posix()),'utf-8-sig')

if __name__=='__main__':
    prepare()
    for k in range(660):
        dest=out/f'f{k:04}.jpg'
        if dest.exists():continue
        desk=c/'desk'/dest.name
        if k>=41:os.link(desk,dest);continue
        fly=Path((w.parent/'chapter-six-paper-axis-speed/cachedir.txt').read_text('utf8'))/'cache/fly'/dest.name
        if not k:os.link(fly,dest);continue
        u=k/41;x=round(1920*u**3*(10+u*(-15+6*u)))
        if not x:os.link(fly,dest);continue
        with Image.open(desk) as d, Image.open(fly) as g:
            im=Image.new('RGB',(1920,1080))
            im.paste(g.crop((x,0,1920,1080)),(0,0))
            im.paste(d.crop((0,0,x,1080)),(1920-x,0))
            im.save(dest,quality=98,subsampling=0)
    for a,b,n in cuts:
        dest=project/'视频'/(n+'.mp4');stage=c/dest.name
        assert not dest.exists()
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-start_number',str(a-82707),'-i',str(out/'f%04d.jpg'),'-frames:v',str(b-a),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','6','-preset','fast','-crf','15','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-g','120','-movflags','+faststart',str(stage)],check=True)
        v=cv2.VideoCapture(str(stage));assert [v.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60];v.release()
        shutil.copyfile(stage,dest)
        print(dest.name,b-a,flush=True)
