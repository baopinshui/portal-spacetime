from pathlib import Path
import sys, os, json, shutil, re, subprocess, hashlib
import imageio_ffmpeg, cv2

w=Path(__file__).resolve().parent
root=w.parents[1]; old=w.parent/'chapter-six-axis-flight';cache=Path((w/'cachedir.txt').read_text('utf8'))
cuts=[
 (0,187,'第六节_A门前等待_视线朝向转轴','第六节_平视转轴_A门前等待'),
 (187,543,'第六节_分屏展开_视线随门映射','第六节_平视转轴_由分屏展开'),
 (543,782,'第六节_轴线机位_受门扫入','第六节_平视转轴_受门扫入'),
 (782,1072,'第六节_轴线机位_门内减速','第六节_平视转轴_门内减速'),
 (1072,1396,'第六节_轴线机位_继续自由飞行','第六节_平视转轴_自由飞行'),
 (1396,1504,'第六节_轴线机位_恰好静止','第六节_平视转轴_恰好静止'),
 (1504,1788,None,'第六节_从B门内回撤再低速入A'),
 (1788,1975,None,'第六节_低速穿门从B出射')]
media=root/'剪辑/视频';edits=[[80532+a,80532+b,o+'.mp4',n+'.mp4'] for a,b,o,n in cuts if o]
(w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
(w/'relink.jsx').write_text((old/'relink.jsx').read_text('utf-8-sig').replace(old.name,w.name),'utf-8-sig')
p=w.parent/'chapter-six-exit-sync'
s=(p/'append.jsx').read_text('utf-8-sig').replace(p.name,w.name).replace('第六节_轴线机位_继续自由飞行','第六节_平视转轴_恰好静止').replace('a===81604&&b===81928','a===81928&&b===82036').replace('a<82036&&b>81928','a<82507&&b>82036')
s=re.sub(r'var edits=.*?;', 'var edits='+json.dumps([[80532+a,80532+b,n+'.mp4'] for a,b,o,n in cuts if o is None],ensure_ascii=False)+';',s)
(w/'append.jsx').write_text(s,'utf-8-sig')
if __name__=='__main__':
    sys.path.insert(0,str(old))
    import compose
    src=(old/'compose.py').read_text('utf8');src=src[src.index('def make(k):'):src.index("if __name__")]
    src=src.replace("cache/'desk'/f","(old/'cache/desk'/f if k<=100 else opening/'desk'/f)")
    ns=dict(vars(compose),cache=cache/'cache',old=old,opening=cache.parent/'portal-ch6-camera-opening')
    exec(src,ns)
    delivery=cache/('cache/delivery' if sys.argv[1]=='previous' else 'cache/refined-delivery');delivery.mkdir(exist_ok=True)
    for a,b,o,n in cuts:
        if bool(o)!=(sys.argv[1]=='previous'):continue
        out=media/(n+'.mp4');stage=(cache if o else cache/'cache/refined')/(n+'.mp4')
        if out.exists():
            if stage.exists() and stage.stat().st_size==out.stat().st_size:continue
            assert not o and hashlib.sha256(out.read_bytes()).digest()==hashlib.sha256((cache/out.name).read_bytes()).digest()
        for k in range(a,b):
            if k<1504:ns['make'](k)
            else:
                jpg=delivery/f'f{k:04d}.jpg'
                if not jpg.exists():os.link(cache/'cache/refined'/jpg.name,jpg)
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-framerate','60','-start_number',str(a),'-i',str(delivery/'f%04d.jpg'),'-frames:v',str(b-a),'-an','-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1','-c:v','libx264','-threads','6','-preset','fast','-crf','15','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-g','120','-movflags','+faststart',str(stage)],check=True)
        v=cv2.VideoCapture(str(stage));assert [v.get(i) for i in (7,3,4,5)]==[b-a,1920,1080,60];v.release()
        replacement=out.with_suffix('.staged.mp4')
        shutil.copyfile(stage,replacement);os.replace(replacement,out);print(n,b-a,flush=True)
