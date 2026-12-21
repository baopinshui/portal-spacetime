import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg

w=Path(__file__).resolve().parent
from trajectory import names,boundaries,release

spec=importlib.util.spec_from_file_location('previous_film',w.parent/'chapter-seven-impact-timing/film.py')
previous=importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
cards=previous.cards
first_clear=426+release

def source(k):
    folder='half' if k<first_clear else 'native'
    raw=cv2.imread(str(w/folder/f'f{k:04}.png'))
    if raw is None:raise FileNotFoundError(f'{folder} {k}')
    return raw[:,:,::-1].copy()

def background(k):
    low=cv2.GaussianBlur(source(k),(0,0),6,borderType=cv2.BORDER_REPLICATE)
    return previous.composition(cv2.resize(low,(1920,1080),interpolation=cv2.INTER_CUBIC))

cards.plate=background

def frame(k):
    if k<first_clear:return cards.frame(k)
    rgb=source(k)
    t=k-first_clear
    if t>=55:return rgb
    low=cv2.resize(rgb,(960,540),interpolation=cv2.INTER_AREA)
    blur=1-cards.ease((t-5)/49)
    if blur>0:
        low=cv2.GaussianBlur(low,(0,0),max(.1,blur*6),borderType=cv2.BORDER_REPLICATE)
        amount=min(1,3*blur)
        rgb=cv2.addWeighted(rgb,1-amount,cv2.resize(low,(1920,1080),interpolation=cv2.INTER_CUBIC),amount,0)
    fade=1-cards.ease(t/36)
    if fade>0:
        front=previous.composition(rgb.copy())
        cards.glyph_painter(front,425,1,cards.center)
        rgb=cv2.addWeighted(rgb,1-fade,front,fade,0)
    return rgb

def encode(idx):
    start=boundaries[idx]-boundaries[0];end=boundaries[idx+1]-boundaries[0]
    filename=names[idx]+'.mp4'
    dest=w.parents[1]/'剪辑/视频'/filename
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y',
         '-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','60','-i','pipe:0','-an',
         '-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1',
         '-c:v','libx264','-threads','8','-crf','15','-g','120','-preset','fast','-pix_fmt','yuv420p',
         '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-movflags','+faststart',str(w/filename)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        for k in range(start,end):process.stdin.write(frame(k).tobytes())
        process.stdin.close()
        if process.wait():raise ValueError(filename)
    cap=cv2.VideoCapture(str(w/filename))
    assert [cap.get(i) for i in [7,3,4,5]]==[end-start,1920,1080,60]
    cap.release()
    assert not dest.exists()
    os.rename(w/filename,dest)

if __name__=='__main__':
    for index in sys.argv[1:]:encode(int(index))
