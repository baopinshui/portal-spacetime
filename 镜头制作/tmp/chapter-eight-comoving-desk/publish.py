from encode import *
samples=[-1,0,21,47,76,133,192,238,239,400,555,556,583,612,647,674,706,765,813,832]
def prepare_scripts():
    insert=(prev/'insert.jsx').read_text('utf-8-sig')
    insert=insert.replace(prev.name,w.name)
    a=insert.index('var sourceRows = ')+len('var sourceRows = ')
    b=insert.index('; file.close()',a)
    insert=insert[:a]+json.dumps(rows,ensure_ascii=False)+insert[b:]
    insert=insert.replace('第七节_自由落体右推桌面黄蓝双线.mp4',fall.name)
    insert=insert.replace("    var already=true;", """    var priorHUD=clips(1,begin-1,begin);
    if(priorHUD.length!==1||frame(priorHUD[0].end)!==begin||priorHUD[0].projectItem.getMediaPath()!==File(media+'"""+hud.name+"""').fsName)throw Error('上一镜参数已变动');
    if(frame(previous[0].outPoint)!==504||frame(priorHUD[0].outPoint)!==504)throw Error('上一镜出点不符');
    var already=true;""")
    insert=insert.replace('，新增过渡 ','，新增 V1 素材 ').replace('编辑前.prproj','before.prproj')
    (w/'install.jsx').write_text(insert,'utf-8-sig')
    jsx=(prev/'proof.jsx').read_text('utf-8-sig').replace(prev.name,w.name)
    jsx=jsx.replace('[125133,125780,126363,127280]',json.dumps([base+k for k in samples]))
    (w/'verify.jsx').write_text(jsx,'utf-8-sig')
    assert '128469' in jsx and '129302' in jsx
def publish():
    for a,b,name in cuts:
        item=out/name
        proof(item,b-a)
        target=media/name
        if not target.exists():os.link(item,target)
        assert os.path.samefile(item,target)
    assert rows==json.loads((w/'edits.json').read_text('utf8'))
    concat=out/'joined.txt'
    concat.write_text(''.join("file '"+name+"'\n" for a,b,name in cuts),'utf8')
    preview=w/'瞬时共动系_时空图预览.mp4'
    sp.run([ff,'-hide_banner','-v','error','-y','-f','concat','-safe','0','-i',concat,'-c','copy','-movflags','+faststart',preview],check=True)
    proof(preview,833)
    sp.run([ff,'-v','error','-xerror','-i',preview,'-f','null','-'],check=True)
if __name__=='__main__':
    prepare_scripts()
    if '--publish' in sys.argv:publish()
