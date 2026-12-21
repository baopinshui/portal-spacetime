from pathlib import Path
import os
import subprocess
import sys
import cv2
import imageio_ffmpeg
from PIL import Image
from build import w,root,start,quote,stack,end,assets

folder=root/'剪辑/视频'
def encode(name,frames,inputs,vf,size):
    dest=folder/name
    assert not dest.exists(),dest
    temp=w/name
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y',
        *map(str,inputs),'-frames:v',str(frames),'-an','-vf',vf,'-c:v','libx264','-threads','8','-preset','fast',
        '-crf','16','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709',
        '-color_trc','bt709','-g','120','-movflags','+faststart',str(temp)],check=True)
    cap=cv2.VideoCapture(str(temp))
    assert [cap.get(i) for i in (7,3,4,5)]==[frames,*size,60]
    cap.release();temp.replace(dest)

def foreground():
    # Full-height crop, anchored to the left to retain both original frame-of-reference labels.
    opts=['-framerate',60,'-start_number',49621,'-i',w/'source/pr-%d.png']
    filt=('crop=1618:1080:0:0,scale=1298:866:flags=lanczos:in_range=pc:out_range=tv:out_color_matrix=bt709,'
          'format=yuv444p,pad=1304:872:3:3:white,format=yuv420p,setsar=1,tpad=stop_mode=clone:stop_duration=12')
    encode(assets[1],end-quote,opts,filt,(1304,872))
    for frame,name in zip([82865,90786],assets[2:4]):
        img=Image.open(w/'source'/f'pr-{frame}.png').convert('RGB')
        photo=Image.new('RGB',(1304,872),'white')
        photo.paste(img.crop((151,0,1769,1080)).resize((1298,866),Image.Resampling.LANCZOS),(3,3))
        assert not (folder/name).exists()
        photo.save(folder/name)
    cross=Image.open(w.parent/'paper-collapse/cross.png').convert('RGBA')
    assert not (folder/assets[4]).exists()
    cross.resize((680,680),Image.Resampling.LANCZOS).save(folder/assets[4])

def background():
    assert (w/'delivery/f1293.jpg').is_file()
    encode(assets[0],end-start,['-framerate',60,'-i',w/'delivery/f%04d.jpg'],
           'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',(1920,1080))

if __name__=='__main__':
    {'foreground':foreground,'background':background}[sys.argv[1]]()
