from pathlib import Path
import json,subprocess,time,sys
import imageio_ffmpeg,cv2
w=Path(__file__).resolve().parent
destination=w.parents[1]/'剪辑/视频'
cuts=json.loads((w/'edits.json').read_text('utf8'))

def frames(name,start,end):
    for i in range(start,end):
        frame=w/name/f'f{i:04d}.png'
        deadline=time.monotonic()+240
        while True:
            if frame.is_file():
                data=frame.read_bytes()
                if data.endswith(bytes.fromhex('49454e44ae426082')):break
            if time.monotonic()>deadline:raise TimeoutError(frame)
            time.sleep(.4)
        yield data

def encode(which):
    index=['lattice','proof','flight'].index(which)
    start,end,_,name=cuts[index]
    count=end-start
    out=w/name
    args=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate','60','-vcodec','png','-i','pipe:0']
    convert='scale=in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1'
    if which=='flight':
        args+=['-loop','1','-framerate','60','-i',str(w/'strain-legend.png'),'-filter_complex',
               '[1:v]format=rgba,fade=t=in:s=556:n=12:alpha=1[bar];[0:v][bar]overlay=x=42:y=32:format=rgb,'+convert+'[v]','-map','[v]']
    else:args+=['-vf',convert]
    args+=['-frames:v',str(count),'-an','-c:v','libx264','-threads','8','-preset','fast','-crf','15','-g','120','-pix_fmt','yuv420p',
           '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(out)]
    clips={'lattice':[('lattice',0,477)], 'proof':[('speed',0,630),('rise',630,1291)], 'flight':[('flight-final',1291,2034)]}[which]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as ff:
        try:
            for clip,a,b in clips:
                for data in frames(clip,a,b):ff.stdin.write(data)
            ff.stdin.close()
            if ff.wait()!=0:raise RuntimeError('ffmpeg '+name)
        except BaseException:
            ff.kill();raise
    reader=cv2.VideoCapture(str(out))
    assert [reader.get(k) for k in (3,4,5,7)]==[1920,1080,60,count],name
    reader.release()
    assert not (destination/name).exists()
    out.replace(destination/name);print(name,count)
if __name__=='__main__':encode(sys.argv[1])
