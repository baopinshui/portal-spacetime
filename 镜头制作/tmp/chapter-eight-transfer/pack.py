from replay import *
import re,shutil
prev=tmp/'chapter-eight-curvature-clock'
samples=[-1,0,10,20,30,40,70,133,134,186,240,314,398,437,438,520,535,550,565,579,580,581,602,614,663]
def pack():
    for a,b,name,_,v in rows:
        file=export/name
        proof(file,b-a,(1546,872) if v else (1920,1080))
        sp.run([ff,'-v','error','-xerror','-i',file,'-f','null','-'],check=True)
    for a,b,name,_,v in rows:
        dest=media/name
        if not dest.exists():shutil.copy2(export/name,dest)
        assert dest.read_bytes()==(export/name).read_bytes()
    (here/'edits.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
    s=(prev/'install.jsx').read_text('utf-8-sig').replace(prev.name,here.name)
    s=re.sub(r'var sourceRows\s*=.*?; file.close',r"var sourceRows=eval('('+file.read()+')'); file.close",s)
    assert 'file.read()' in s and '129744' not in s
    s=s.replace('end = rows[rows.length-1][2]','end = Math.max(rows[0][2],rows[1][2])')
    s=s.replace('129768','130033').replace('129490','129768').replace('!==278','!==265').replace('第八节_等距描出第二条世界线','第八节_门内曲率与双门走时')
    s=s.replace('v===0?130033:begin','begin').replace('新增转场与双钟素材','新增背景与推导回放')
    s=s.replace('    var already=true;',r"""    function fx(c,key){
        for(var j=0;j<c.components.numItems;j++)if(c.components[j].matchName===key)return c.components[j].properties;
        throw Error('找不到 '+key);
    }
    function inset(c){
        var motion=fx(c,'AE.ADBE Motion'),alpha=fx(c,'AE.ADBE Opacity')[0];
        motion[0].setValue([.5,.5],false);motion[1].setValue(100,false);
        function time(k){var t=new Time();t.ticks=String(Number(c.inPoint.ticks)+k*ticks);return t;}
        function key(k,u){var t=time(k);alpha.addKey(t);alpha.setValueAtKey(t,100*u*u*u*(10+u*(-15+6*u)),false);}
        alpha.setTimeVarying(true);
        for(var k=0;k<=40;k+=2)key(k,k/40);
        for(var k=520;k<=580;k+=2)key(k,(580-k)/60);
        if(Math.abs(alpha.getValueAtTime(time(20))-50)>.1 || Math.abs(alpha.getValueAtTime(time(480))-100)>.1 ||
           Math.abs(alpha.getValueAtTime(time(550))-50)>.1 || alpha.getValueAtTime(time(580))>.1)throw Error('淡入淡出不符');
    }
    var already=true;""")
    s=s.replace("throw Error('时间线与素材不符 '+row[3]);","throw Error('时间线与素材不符 '+row[3]);\n            if(row[0]===1)inset(here[0]);")
    assert s.count('inset(')==2 and 'begin,end).length' in s
    (here/'install.jsx').write_text(s,'utf-8-sig')
    check=(prev/'check.jsx').read_text('utf-8-sig').replace(prev.name,here.name)
    check=re.sub(r'var samples=\[.*?\]', 'var samples='+str([start+k for k in samples]),check)
    (here/'check.jsx').write_text(check,'utf-8-sig')
if __name__=='__main__':pack()
