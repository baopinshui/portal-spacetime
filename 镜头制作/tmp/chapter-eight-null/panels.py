from nullview import *
from rays import raw
from plot import ft
from 分割线 import draw_divider
endpush=473
def view(k,j):
    n,h=lens(k,min(j,2))[0]
    return Image.frombytes('RGB',(n,h),(raw/f'{k}-{j}.rgb').read_bytes())
@lru_cache(1)
def previous():return Image.open(wd/'prev.png').convert('RGB')
@lru_cache(1)
def paper0():return previous().crop((960,0,1920,1080))
@lru_cache(1)
def tag():return params(False).crop((0,0,345,240))
@lru_cache(1)
def gravity():return old.hud.crop((0,0,420,140))
@lru_cache(360)
def smalltype(s,m):
    p=Image.new('RGBA',(540,118))
    d=ImageDraw.Draw(p)
    d.text((6,55),s,font=ft(m),anchor='lm',stroke_width=4,stroke_fill=(35,35,37),fill=(252,251,246))
    return p.resize((270,59),Image.Resampling.LANCZOS)
def baseview(k):
    dim,r=setup(k)
    pic=Image.new('RGB',(1920,1080))
    panel=view(k,0)
    pic.paste(panel)
    paste(pic,tag(),(13,165))
    paste(pic,gravity(),(0,0),1-smooth(k,20,54)+smooth(k,t0,t0+15))
    if k<16:
        pic.paste(Image.blend(previous().crop((0,0,960,1080)),panel.crop((0,0,960,1080)),smooth(k,0,16)))
        if k>0:
            paste(pic,tag(),(13,165),smooth(k,0,16))
            paste(pic,gravity(),(0,0),smooth(k,0,16))
    if k>=t0:paste(pic,smalltype('T = %.4f s'%optical(k),33),(12,398),smooth(k,t0,t0+13))
    if k<80:
        pic.paste(paper0(),(dim,0))
        if k:draw_divider(pic,dim,60+k,exit_frame=140)
    elif k>111:
        pic.paste(view(k,1),(dim,0))
        draw_divider(pic,dim,k-111)
    return pic
def loupe(pic,k,auto):
    if k<=256:return
    u=smooth(k,256,281)
    x,y=591,19
    d=ImageDraw.Draw(pic,'RGBA')
    rad=480*lens(k,2)[3]/lens(k,0)[3]
    a=int(203*u*(1-smooth(k,296,373)))
    b=(480-rad,540-rad,480+rad,540+rad)
    if a:
        for p,q in [((b[0],b[1]),(x,y)),((b[2],b[3]),(x+348,y+348))]:
            d.line([p,q],(31,40,45,a//2),width=2)
        d.rectangle(b,outline=(26,41,49,a),width=2)
    zoom=view(k,3 if auto else 2)
    z=Image.new('RGB',(356,356),(39,42,45))
    z.paste((250,250,246),(2,2,354,354));z.paste(zoom,(4,4))
    hfov=2*math.degrees(math.atan(lens(k,2)[3]))
    paste(z,smalltype('FOV %.2f°'%hfov,25),(11,302))
    if u<1:z=Image.blend(pic.crop((x-4,y-4,x+352,y+352)),z,u)
    pic.paste(z,(x-4,y-4))
def front(k,auto=True):
    pic=baseview(min(k,freeze))
    loupe(pic,min(k,freeze),auto)
    return pic
if __name__=='__main__':
    sheet=Image.new('RGB',(1440,1350))
    for i,k in enumerate([0,13,34,54,80,111,140,165,232,274,312,364,395,415,416]):
        p=front(k,k!=416)
        sheet.paste(p.resize((480,270),Image.Resampling.LANCZOS),(480*(i%3),270*(i//3)))
    sheet.save(wd/'front.jpg',quality=96,subsampling=0)
