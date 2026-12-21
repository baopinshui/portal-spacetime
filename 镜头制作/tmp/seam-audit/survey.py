from pathlib import Path
d=Path('tmp/seam-audit');rows=[l.split('|',3) for l in (d/'items.txt').read_text(encoding='utf-8-sig').splitlines()]
frames=sorted({(int(a)+int(b)-1)//2 for tr,a,b,_ in rows} | set(range(30,12525,75)) | {5516,9958,10018})
tm='''(function(){var s=app.project.activeSequence,T=Number(s.timebase);if(s.name!="传送门")throw Error("wrong sequence");app.enableQE();var q=qe.project.getActiveSequence();function time(n){var t=new Time();t.ticks=String(n*T);return t;}var frames=FRAMES;for(var i=0;i<frames.length;i++){var n=frames[i];q.exportFramePNG(time(n).getFormatted(time(1),108),File("D:/传送门/tmp/seam-audit/timeline/p"+n+".png").fsName);}return frames.length;})();'''
(d/'survey.jsx').write_text(tm.replace('FRAMES',str(frames)),encoding='utf-8-sig')
