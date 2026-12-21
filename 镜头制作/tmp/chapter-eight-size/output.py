from film import *
import os,json,subprocess as sp
sys.path.insert(0,str(w.parent/'chapter-eight-comoving-desk'))
import encode as en
ff=en.ff
cuts=[0,239,569,808,1007,1337,1602,1919,2262,2657,2961,3161]
titles='有限厚度门与尘埃 门内汇聚与平行出射 厚门转等大物体 起点等大比较 穿门路径等号 原地路径等号 重逢尺度比较 厚门二维弹性体 厚门应力与回弹 Weyl长度输运 尺度和乐公式'.split()
rows=[[140073+a,140073+b,'第八节_'+name+'.mp4','',0] for a,b,name in zip(cuts,cuts[1:],titles)]
def publish(name):
 if not (media/name).exists():os.link(w/name,media/name)
 assert os.path.samefile(w/name,media/name)
def join(files,name,n):
 txt=w/(name+'.txt')
 txt.write_text(''.join("file '"+fn+"'\n" for fn in files),'utf8')
 sp.run([ff,'-v','error','-n','-f','concat','-safe','0','-i',txt,'-c','copy','-movflags','+faststart',w/name],check=True)
 en.proof(w/name,n)
if __name__=='__main__':
 (w/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
 for a,b,name,_,v in rows:
    temp=w/('test_'+name)
    if not (w/name).exists():
        with en.encode(temp) as f:
            for k in range(a-140073,b-140073):
                f.write(memoryview(render(k)))
        en.proof(temp,b-a)
        temp.rename(w/name)
    else:en.proof(w/name,b-a)
    publish(name)
 join([r[2] for r in rows],'有限厚度门与尺度和乐.mp4',3161)
