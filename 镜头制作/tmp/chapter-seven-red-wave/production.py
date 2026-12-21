from pathlib import Path
import json
import os
import subprocess as sp

w=Path(__file__).resolve().parent
root=w.parents[1]
pair=w.parent/'chapter-seven-desk-pair'
ff=next((Path(os.environ['LOCALAPPDATA'])/'Microsoft/WinGet/Packages').glob('yt-dlp.FFmpeg*/**/ffmpeg.exe'))
old='第七节_气凝胶分为黏液块与玻璃_原版材质.mp4'
split='第七节_气凝胶分为黏液块与红砂岩.mp4'
captions=json.loads((w/'expected.json').read_text('utf8'))
one,two=captions[431:433]
rows=[[121682,one[0],split,'',0],
      [one[0],one[1],'第七节_凝胶与红砂岩速度应力剖面.mp4','',0],
      [two[0],two[1],'第七节_凝胶回弹与红砂岩碎裂.mp4','',0]]
def probe(p,count):
    info=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-select_streams','v:0','-show_streams','-of','json',p]))['streams'][0]
    assert (info['width'],info['height'],info['avg_frame_rate'],int(info['nb_frames']))==(1920,1080,'60/1',count)
def encode(a,b,out):
    sp.run([ff,'-loglevel','error','-y','-framerate','60','-start_number',str(a-rows[0][0]),
            '-i',w/'frames/f%04d.jpg','-frames:v',str(b-a),'-an','-vf',
            'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,setsar=1',
            '-c:v','libx264','-crf','14','-preset','fast','-threads','6','-pix_fmt','yuv420p','-color_range','tv',
            '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-movflags','+faststart',out],check=True)
    probe(out,b-a)

def build():
    for a,b,name,_,_ in rows:
        dest=root/'剪辑/视频'/name
        out=w/name
        encode(a,b,out)
        if not dest.exists(): os.link(out,dest)
        assert os.path.samefile(out,dest)
    (w/'swap.json').write_text(json.dumps(rows[:1],ensure_ascii=False),'utf8')
    (w/'edits.json').write_text(json.dumps(rows[1:],ensure_ascii=False),'utf8')
    jsx=(pair/'relink.jsx').read_text('utf-8-sig').replace(pair.name,w.name).replace('edits.json','swap.json')
    jsx=jsx.replace("row[2].replace(/_原版材质\\.mp4$/, '.mp4')",json.dumps(old,ensure_ascii=False))
    jsx=jsx.replace('w.item.changeMediaPath(w.fresh.fsName, true);','w.item.changeMediaPath(w.fresh.fsName, true); w.item.name=w.fresh.displayName; w.clip.name=w.fresh.displayName;')
    (w/'swap.jsx').write_text(jsx,'utf-8-sig')
    jsx=(pair/'install.jsx').read_text('utf-8-sig').replace(pair.name,w.name)
    jsx=jsx.replace('第七节_白方块软化与气凝胶_环绕远景_14度.mp4',split)
    (w/'append.jsx').write_text(jsx,'utf-8-sig')
    jsx=(pair/'preview.jsx').read_text('utf-8-sig').replace(pair.name,w.name)
    jsx=jsx.replace('121766',str(rows[-1][1]))
    (w/'preview.jsx').write_text(jsx,'utf-8-sig')
    print([(a,b,n) for a,b,n,_,_ in rows])
if __name__=='__main__':build()
