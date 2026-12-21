from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

w=Path(__file__).resolve().parent
root=w.parents[1]
name='第六节_记忆性与和乐的短提示.png'
text='*有没有感觉这里不允许记忆性看起来和前文的和乐矛盾？本节末会回答这个问题'
if __name__=='__main__':
    scale=2
    img=Image.new('RGBA',(1920*scale,1080*scale))
    draw=ImageDraw.Draw(img)
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',37*scale)
    xy=(60*scale,72*scale)
    draw.text(xy,text,font=font,anchor='lm',stroke_width=5,stroke_fill='#182029',fill='white')
    img=img.resize((1920,1080),Image.Resampling.LANCZOS)
    assert img.getbbox()[2]<1870 and img.getbbox()[3]<100
    img.save(root/'剪辑/视频'/name)
    before=w.parent/'chapter-six-clock-holonomy-tip'
    (w/'program').mkdir(exist_ok=True)
    proof=(before/'gradient-proof.jsx').read_text('utf-8-sig').replace(before.name+'/gradient-program',w.name+'/program')
    (w/'proof.jsx').write_text(proof,'utf-8-sig')
