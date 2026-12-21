from pathlib import Path
d=Path(__file__).resolve().parent
old=d.parent/'chapter-eight-chair-flow'
s=(old/'finish.py').read_text('utf8')
s=s.replace("tag='第八节_左甩椅子与顺时针绕行_频移'","tag='第八节_纯类空测地线与尺度和乐'")
s=s.replace("frames=[a[len(a)//2] for a in json.loads((d/'flight.json').read_text())]","from scene import N,begin,finish\nframes=json.loads((d/'poses.json').read_text())")
s=s.replace("'356'","str(N)").replace("356","N")
s=s[:s.index('def panels():')]+'''def panels():
    base=Image.new('RGBA',(320,316))
    lines=[(0,'光速：299792458 m/s'),(32,'相机四速：视作静态观者'),
           (136,'房间：R=9 m  H=8 m'),(168,'中心柱：R=1 m'),(208,'Weyl 场：自由涡')]
    for y,text in lines:
        im=line_image(text,(255,255,255))
        assert im.width<=base.width
        base.alpha_composite(im,(0,y))
    def change(group,position,words,t):
        a=min(1,max(0,(35-t)/15))
        color=tuple(round(255+(p-255)*a) for p in orange)
        ink=line_image(words,color)
        assert ink.width<=320
        group.alpha_composite(ink,(0,position))
    for k,pose in enumerate(frames):
        plate=base.copy()
        assert pose['c']==299792458 and pose['scale']==pose['chair']['scale']==2
        assert pose['spacelike']==(k>=begin)
        change(plate,64,'频移：'+('开' if pose['shift'] else '关'),k-begin if k>=begin else 99)
        change(plate,96,'光路：'+('纯类空测地线' if pose['spacelike'] else '零测地线'),k-finish if k>=begin else 99)
        change(plate,240,'随身尺度：×2.000',k+25)
        change(plate,272,'椅子尺度：×2.000',k+23)
        yield plate.tobytes()
''' +s[s.index('def labels():'):]
(d/'finish.py').write_text(s,encoding='utf8')
s=(d.parent/'chapter-eight-chair'/'install.jsx').read_text('utf-8-sig')
s=s.replace('chapter-eight-chair/','chapter-eight-spacelike/').replace('start=130640,end=130996,duration=356','start=130996,end=131578,duration=582').replace('130202,start','130640,start')
s=s.replace("prev=pair('零测地线的重参数化'),files=pair('左甩椅子与顺时针绕行')","prev=pair('左甩椅子与顺时针绕行_频移'),files=pair('纯类空测地线与尺度和乐')")
(d/'install.jsx').write_text(s,encoding='utf-8-sig')