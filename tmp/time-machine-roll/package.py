from pathlib import Path
d=Path('tmp/time-machine-roll');src=Path('tmp/time-machine-direct-return')
s=(src/'pack.py').read_text('utf-8-sig').replace('time-machine-direct-return','time-machine-roll').replace('第四节_时间机器_擦身时转向静止方块','第四节_时间机器_擦身顺势右滚').replace('第四节_静止方块身后接续穿门','第四节_时间机器_右滚归位再次穿门')
(d/'pack.py').write_text(s,'utf8')
s=(src/'install.jsx').read_text('utf-8-sig').replace("['第四节_时间机器_对钟与擦过过去的自己_无分屏文字','第四节_时间机器_擦身时转向静止方块'","['第四节_时间机器_擦身时转向静止方块','第四节_时间机器_擦身顺势右滚'").replace("['第四节_回到静止方块身后再次穿门','第四节_静止方块身后接续穿门'","['第四节_静止方块身后接续穿门','第四节_时间机器_右滚归位再次穿门'").replace('time-machine-direct-return/','time-machine-roll/');(d/'install.jsx').write_text(s,'utf8')
