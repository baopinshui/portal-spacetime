from pathlib import Path
import json,os,re,shutil,subprocess
from PIL import Image
import cv2,imageio_ffmpeg

w=Path(__file__).resolve().parent;c=Path((w/'cachedir.txt').read_text('utf8'));project=w.parents[1]/'剪辑'
cuts=[(82707,82746,'第六节_回到桌面纸上的双门'),(82746,83102,'第六节_纸上相机相对转轴的入射速度'),(83102,83367,'第六节_纸上相机相对蓝门的出射速度')]
out=c/'composite';out.mkdir(exist_ok=True)
proof=c/'program';proof.mkdir(exist_ok=True)
checks=[0,12,24,41,72,129,175,200,216,222,228,252,305,394,395,488,560,659]

def prepare():
    s=(w.parent/'chapter-six-static-return/append.jsx').read_text('utf-8-sig').replace('chapter-six-static-return',w.name).replace('before.prproj','before-传送门.prproj')
    s=s.replace('第六节_平视转轴_恰好静止','第六节_放慢穿越通道与B门出射').replace('a===81928&&b===82036','a===82320&&b===82707').replace('a<82507&&b>82036','a<83367&&b>82707')
    s=re.sub(r'var edits=.*?;','var edits='+json.dumps([[a,b,n+'.mp4'] for a,b,n in cuts],ensure_ascii=False)+';',s)
    (w/'append.jsx').write_text(s,'utf-8-sig')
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
        fly=c/'cache/fly'/dest.name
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
