"""Apply the v3.3 output transform to the active simulation layers at 60 fps."""
from pathlib import Path
from contextlib import ExitStack
import json, os, subprocess as sp, sys
import numpy as np
from numba import njit

w=Path(__file__).resolve().parent
root=w.parents[1]
audit=w.parent/'chapter-seven-light-audit'
media=root/'剪辑/视频'
dest=media/'第七节显示曲线修正'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
fixes={111663,113147,113265,113562,113598,114153,114297,114337,114931,116056,116971,117438,117729,118020,118337,118654,119105,119432,120155,120455}
rows=[r for r in json.loads((w/'source-clips.json').read_text('utf-8-sig')) if r[1] in fixes and r[4].endswith('.mp4') and (r[1]!=111663 or r[0]==2)]
assert len(rows)==20
def curve(x):
    c=x+x*(1-x)*(.425+x*(.441-.510*x))
    y=c@np.array([.2126,.7152,.0722])
    return np.rint(np.clip(y[...,None]+1.1*(c-y[...,None]),0.,1.)*255).astype('uint8')

def make_lut():
    table=np.empty((256,256,256,3),np.uint8)
    grid=np.zeros((256,256,3),np.float64)
    grid[:,:,1],grid[:,:,2]=np.meshgrid(np.arange(256)/255,np.arange(256)/255,indexing='ij')
    for r in range(256):
        grid[:,:,0]=r/255;table[r]=curve(grid)
    return table

@njit(cache=True,nogil=True)
def paint(pic,table,left,top,right,bottom):
    for y in range(top,bottom):
        for x in range(left,right):
            r,g,b=pic[y,x]
            pic[y,x,0]=table[r,g,b,0];pic[y,x,1]=table[r,g,b,1];pic[y,x,2]=table[r,g,b,2]

def ease(x):
    x=min(1,max(0,x));return x**3*(10-15*x+6*x*x)

def scope(a,k,W,H):
    # Pixel boundaries come from the original desk, screen-push and split compositors.
    rect=[0,0,W,H];bars=[]
    def vertical(x,y=0,thick=2):
        if 0<=x<W:bars.append((x,y,min(x+thick,W),H))
    def horizontal(y,thick=2):
        if 0<=y<H:bars.append((0,y,W,min(y+thick,H)))
    if a==111663:rect=[3,3,W-3,H-3]
    elif a==113562:vertical(959,H-2*round(540*ease(k/36)))
    elif a in (113598,114153):vertical(959)
    elif a==114297:
        vertical(959);d=round(540*ease(k/39))
        if d:horizontal(H-d)
    elif a==114337:vertical(959);horizontal(539)
    elif a==114931 and k<135:
        z=ease(k/135);vertical(1919-round(960*(1+z)));horizontal(round(540*(1+z))-1)
    elif a==116056:rect[2]=round(W*(1-ease(k/42)))
    elif a==116971:
        y=round(H*(1-ease(k/43)));rect[1]=y;vertical(639,y);vertical(1279,y)
    elif a==117438 and k<55:
        # The input video uses 4:2:0; overlay floors the horizontal offset to even positions.
        slide=640*ease(k/55)
        left=(int(-slide)//2)*2;right=(int(1280+slide)//2)*2
        vertical(left+638);vertical(right)
    elif a in (119432,120155):
        l=960 if a==120155 else 2*(int(960*ease(k/67)-960)//2)+960
        if l>=2:vertical(l-2)
    elif a==120455:
        d=round(W*ease(k/65));rect[2]=W-d;vertical(958-d)
    return rect,bars

def info(path):
    return json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-select_streams','v:0','-show_streams','-of','json',path]))['streams'][0]

def decoder(path):
    return sp.Popen([ff,'-v','error','-threads','3','-i',path,'-an','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24','-f','rawvideo','-threads','2','-'],stdout=sp.PIPE)

def native_part(a):
    if a==113147:return ('pull',0,55,0)
    if a==117438:return ('volume',155,291,0)
    if a==117729:return ('volume',0,291,136)
    if a==118020:return ('volume',0,29,427)

def encode(row,table,refresh=False):
    v,a,b,ip,path,*_=row;src=Path(path);target=dest/src.name
    meta=info(src);W,H,n=[int(meta[t]) for t in ('width','height','nb_frames')]
    assert meta['avg_frame_rate']=='60/1' and b-a+ip<=n
    if not refresh and target.exists() and int(info(target)['nb_frames'])==n:return
    stage=w/(str(a)+'.pending.mp4');native=native_part(a)
    args=[ff,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','60','-i','-','-an','-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1','-c:v','libx264','-crf','13','-preset','veryfast','-threads','6','-colorspace','bt709','-color_range','tv','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',stage]
    print('START',a,src.name,n,flush=True)
    with ExitStack() as handles:
        dec=decoder(src);handles.callback(dec.kill);handles.callback(dec.stdout.close)
        if native:
            tag,lo,hi,skip=native
            passes=[]
            for name in (tag,'untreated-'+tag):
                part=decoder(w/(name+'.mp4'));handles.callback(part.kill);handles.callback(part.stdout.close)
                for i in range(skip):assert len(part.stdout.read(W*H*3))==W*H*3
                passes.append(part)
        enc=sp.Popen(args,stdin=sp.PIPE);handles.callback(enc.kill);handles.callback(enc.stdin.close)
        for k in range(n):
            raw=dec.stdout.read(W*H*3)
            if len(raw)!=W*H*3:raise EOFError((src,k))
            if native and lo<=k<hi:
                # Apply only the difference between two identical native replays.
                # Preserve the existing plate's encode and the pre-graded paper decal.
                paired=[p.stdout.read(W*H*3) for p in passes]
                assert all(len(data)==len(raw) for data in paired)
                delta=np.frombuffer(paired[0],np.uint8).astype(np.int16)-np.frombuffer(paired[1],np.uint8)
                buf=np.clip(np.frombuffer(raw,np.uint8)+delta,0,255).astype(np.uint8)
            else:
                rect,bars=scope(a,k,W,H)
                if rect[0]>=rect[2] or rect[1]>=rect[3]:buf=raw
                else:
                    pic=np.frombuffer(raw,np.uint8).reshape(H,W,3).copy()
                    saved=[pic[y:Y,x:X].copy() for x,y,X,Y in bars]
                    paint(pic,table,*rect)
                    for (x,y,X,Y),part in zip(bars,saved):pic[y:Y,x:X]=part
                    buf=pic
            enc.stdin.write(buf)
        enc.stdin.close()
        if enc.wait()!=0:raise RuntimeError(stage)
    out=info(stage)
    assert all(out[k]==meta[k] for k in ['width','height','nb_frames','avg_frame_rate'])
    os.replace(stage,target)
    print('DONE',a,flush=True)

def manifest():
    dest.mkdir(exist_ok=True)
    manifest=[[v,a,b,ip,path,str(dest/Path(path).name),int(info(path)['nb_frames'])] for v,a,b,ip,path,*_ in rows]
    (w/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False),'utf8')
if __name__=='__main__':
    manifest()
    tbl=make_lut();paint(np.zeros((2,2,3),dtype=np.uint8),tbl,0,0,2,2)
    ids={int(v) for v in sys.argv[1:] if v!='--refresh'}
    for r in sorted(rows,key=lambda r:r[1]):
        if not ids or r[1] in ids:encode(r,tbl,'--refresh' in sys.argv)
