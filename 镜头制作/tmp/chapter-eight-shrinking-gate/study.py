from deliver import *
samp=[16,56,112,166,215,230,245,265,286,310,331,366]
sheet=Image.new('RGB',(3*496,4*279))
closeup=Image.new('RGB',(3*440,2*412))
for i,k in enumerate(samp):
    bg,fg=output(k)
    img=Image.alpha_composite(Image.fromarray(bg).convert('RGBA'),Image.fromarray(fg)).convert('RGB')
    sheet.paste(img.resize((496,279),Image.Resampling.LANCZOS),(i%3*496,i//3*279))
    if k in (16,112,245,366):
        img.crop((0,125,450,557)).save('side-%d.png'%k)
    if i>=6:closeup.paste(img.crop((1200,337,1640,749)),(i%3*440,(i//3-2)*412))
sheet.save('study.jpg',quality=97)
closeup.save('blocks.jpg',quality=98)
