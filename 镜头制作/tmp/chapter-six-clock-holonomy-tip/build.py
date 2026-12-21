from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

w=Path(__file__).resolve().parent
root=w.parents[1]
asset=root/'剪辑/视频/第六节_门面和乐与参考时钟提示.png'
start,end=89195,90098
frames=[start-1,start,start+7,start+30,89333,89434,89647,89872,89984,end-15,end-1,end]
lines=[
    '*事实上，我们可以一直坚持完全局域，这使得不仅门之间有和乐效应，',
    '门面上不同区域也有和乐效应，且门真正在每个局部都完全平权对称；',
    '我们也可以一直坚持一致性，一开始就选择保留全局唯一时间。但是最终我做出了一个混合的选择，',
    '在门之间保留了和乐性质，在门面内又选择了门心为参考时钟，因为这样构造的传送门性质最符合我的直觉。',
]

if __name__=='__main__':
    S=2
    img=Image.new('RGBA',(1920*S,1080*S))
    pen=ImageDraw.Draw(img)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',37*S)
    x0=60*S
    indent=round(font.getlength('*'))
    for j,(line,y) in enumerate(zip(lines,[72,122,185,235])):
        xy=(x0+(indent if j else 0),y*S)
        bounds=pen.textbbox(xy,line,font=font,anchor='lm',stroke_width=5)
        assert bounds[2] < (1920-48)*S
        pen.text(xy,line,font=font,anchor='lm',stroke_width=5,stroke_fill='#182029',fill='white')
    img=img.resize((1920,1080),Image.Resampling.LANCZOS)
    assert img.getbbox()[3] < 265
    img.save(asset)
    export=(w.parent/'chapter-six-reference-clock/proof.jsx').read_text('utf-8-sig')
    import re
    export=re.sub(r'var frames=\[.*?\]','var frames='+str(frames),export)
    for folder in ['before','after']:
        (w/folder).mkdir(exist_ok=True)
        (w/(folder+'.jsx')).write_text(export.replace('chapter-six-reference-clock/program',w.name+'/'+folder),'utf-8-sig')
