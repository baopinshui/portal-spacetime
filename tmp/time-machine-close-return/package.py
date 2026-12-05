from pathlib import Path
d=Path('tmp/time-machine-close-return');src=Path('tmp/time-machine-roll')
p=(src/'pack.py').read_text('utf-8-sig').replace('time-machine-roll','time-machine-close-return').replace('第四节_时间机器_擦身顺势右滚','第四节_时间机器_贴近静止方块顶面').replace('第四节_时间机器_右滚归位再次穿门','第四节_时间机器_越过顶边接续穿门').replace("(fix/'f0385.jpg',repeat/'f0161.jpg')","(fix/'f0385.jpg',fix/'f0386.jpg')").replace("(fix/f'f{i+225:04}.jpg' if i<161 else repeat/f'f{i:04}.jpg')","(fix/f'f{i+225:04}.jpg')")
(d/'pack.py').write_text(p,'utf8')
p=(src/'install.jsx').read_text('utf-8-sig').replace("['第四节_时间机器_擦身时转向静止方块','第四节_时间机器_擦身顺势右滚'", "['第四节_时间机器_擦身顺势右滚','第四节_时间机器_贴近静止方块顶面'").replace("['第四节_静止方块身后接续穿门','第四节_时间机器_右滚归位再次穿门'", "['第四节_时间机器_右滚归位再次穿门','第四节_时间机器_越过顶边接续穿门'").replace('time-machine-roll/','time-machine-close-return/').replace('[0,65,145,225]','[0,92,225,350]')
(d/'install.jsx').write_text(p,'utf8')
p=(src/'preview.py').read_text('utf-8-sig').replace('time-machine-roll','time-machine-close-return').replace('range(498)','range(775)').replace('接点前后的连续运镜','贴近方块越过顶边')
(d/'preview.py').write_text(p,'utf8')
