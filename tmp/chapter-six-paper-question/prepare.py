import json
import os
import re
from pathlib import Path

w = Path(__file__).resolve().parent
old = w.parent / 'chapter-six-paper-offaxis'
project = w.parents[1] / '剪辑'
cache = Path(os.environ['TEMP']) / 'portal-ch6-paper-question'
start, clause, end = 83367, 83658, 83923
cuts = [(start, clause, '第六节_黄门追上后退的相机.mp4'), (clause, end, '第六节_蓝门出口的问号.mp4')]
checks = [-1, 0, 25, 65, 100, 155, 185, 215, 245, 257, 280, 290, 291, 318, 420, 555]

if __name__ == '__main__':
    cache.mkdir(exist_ok=True)
    (cache / 'program').mkdir(exist_ok=True)
    previous = (old / 'shot.js').read_text('utf8')
    tail = (w / 'continuation.js').read_text('utf8')
    shot = previous[:previous.index('  const visA=')] + tail + '\n' + previous[previous.index('async function setupDesk'):]
    (w / 'shot.js').write_text(shot, 'utf8')
    desk = (old / 'desk.cjs').read_text('utf8').replace('portal-ch6-paper-offaxis', cache.name)
    desk = desk.replace('[0,72,135,190,218,243,280,395,535,659]', str(checks[1:])).replace('length:660', f'length:{end-start}')
    desk = desk.replace("'splitDesk('+k+", "'splitDesk('+(k+660)+")
    (w / 'desk.cjs').write_text(desk, 'utf8')
    append = (w.parent / 'chapter-six-paper-axis-speed/append.jsx').read_text('utf-8-sig')
    append = append.replace('chapter-six-paper-axis-speed', w.name).replace('before-传送门.prproj', 'before.prproj')
    append = append.replace('第六节_放慢穿越通道与B门出射.mp4', '第六节_偏轴出蓝门与速度对照.mp4')
    append = append.replace('a===82320&&b===82707', f'a===83102&&b==={start}')
    append = append.replace('a<83367&&b>82707', f'a<{end}&&b>{start}')
    append = append.replace("if(!joined||!backup.exists)throw Error('前一镜或备份状态有变');", "if(!joined||backup.exists)throw Error('前一镜或备份状态有变');")
    append = append.replace('var assets=[],placed=[];', "save();if(!project.copy(backup.fsName))throw Error('备份失败');\n    var assets=[],placed=[];")
    append = re.sub(r'var edits=\[.*?\];', 'var edits=' + json.dumps(cuts, ensure_ascii=False) + ';', append)
    (w / 'append.jsx').write_text(append, 'utf-8-sig')
    proof = (old / 'proof.jsx').read_text('utf-8-sig').replace('portal-ch6-paper-offaxis', cache.name)
    proof = re.sub(r'var frames=\[.*?\]', 'var frames=' + json.dumps([start + k for k in checks]), proof)
    (w / 'proof.jsx').write_text(proof, 'utf-8-sig')
