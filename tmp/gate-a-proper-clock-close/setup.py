from pathlib import Path
d=Path('tmp/gate-a-proper-clock-close')
s=Path('tmp/holonomy-split-emphasis/grade.py').read_text('utf-8-sig')
s=s.replace('start=49970;end=51525;origin=49946','start=51525;end=51592;origin=start').replace('第四节_分屏双侧性质明暗.mov','第四节_A门全屏入场明暗衔接.mov').replace('edge=1920-math.floor(960*ease((f-origin-24)/105)+.5)','edge=960+math.floor(960*ease((f-origin-4)/85)+.5)').replace('w=ease((f-start)/70)-2*ease((f-50116)/24)+2*ease((f-50917)/22)-2*ease((f-51342)/22)','w=-1+ease((f-origin-4)/62)')
(d/'grade.py').write_text(s,'utf8')
s=Path('tmp/holonomy-split-emphasis/install.jsx').read_text('utf-8-sig').replace('第四节_和乐与纸面滑孔_连续运镜分屏滑入.mp4','第四节_和乐与纸面滑孔_对照续镜.mp4').replace('c.start.ticks/T===49946&&c.end.ticks/T===50917','c.start.ticks/T===50917&&c.end.ticks/T===51525').replace("0,50917,51525,'第四节_和乐与纸面滑孔_对照续镜.mp4'","0,51525,51928,'第四节_A门近景与两侧固有时钟.mp4'").replace("1,49970,51525,'第四节_分屏双侧性质明暗.mov'","1,51525,51592,'第四节_A门全屏入场明暗衔接.mov'")
(d/'install.jsx').write_text(s,'utf8')
s=Path('tmp/holonomy-paper-return/proof.jsx').read_text('utf-8-sig').replace('tmp/holonomy-paper-return/','tmp/gate-a-proper-clock-close/').replace('i<3','i<6').replace('48685,49110,49653','51524,51525,51577,51675,51775,51927')
(d/'proof.jsx').write_text(s,'utf8')
