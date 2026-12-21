"""Render side-label proofs only, on the existing Premiere proof frames."""
import sys,os,subprocess as sp
from pathlib import Path
d=Path(__file__).resolve().parent
sys.path.insert(0,str(d.parent/'film-parameter-overlay'))
from make import line_image,orange,ff
from PIL import Image
out=d/'侧标打样'
out.mkdir(exist_ok=True)
def label(state):
    vortex=state!='zero'
    lines=[
        (0,'光速：未模拟'),(32,'相机四速：视作静态观者'),(64,'频移：关'),(96,'光路：普通透视'),
        (136,'房间：R=9 m  H=8 m'),(168,'中心柱：R=1 m'),
        (208,'Weyl 场：'+('自由涡' if vortex else '关')),(240,'随身尺度：×1.000')]
    plate=Image.new('RGBA',(320,284))
    for y,text in lines:
        art=line_image(text,orange if y==208 and state=='change' else (255,255,255))
        plate.alpha_composite(art,(0,y))
        print(text,art.width) if state=='change' else None
    plate.save(out/f'{state}.png')
def preview(frame,state):
    label(state)
    sp.run([ff,'-loglevel','error','-y','-i',d/f'pr-{frame}.png','-i',out/f'{state}.png','-filter_complex','[0][1]overlay=x=13:y=165:format=rgb','-frames:v','1',out/f'样帧-{frame}.png'],check=True)
for i,s in [(129710,'zero'),(130040,'change'),(130119,'full'),(130523,'proof')]:preview(i,s)
sp.run([ff,'-loglevel','error','-y','-i',out/'样帧-129710.png','-i',out/'样帧-130040.png','-filter_complex','[0]crop=343:360:0:105[l];[1]crop=343:360:0:105[r];[l][r]hstack=inputs=2','-frames:v','1',out/'场开启前后.png'],check=True)