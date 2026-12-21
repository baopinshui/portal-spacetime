from pathlib import Path
d=Path('tmp/seam-audit')
s=Path('tmp/curv-travel/finish.py').read_text(encoding='utf-8-sig')
s=s.replace("D=Path('tmp/curv-travel')","D=Path('tmp/seam-audit/curv')").replace("Path('剪辑/视频/第一节_桌面上的传送门性质_侧视网格.mp4')","Path('tmp/seam-audit/props/fixed.mp4')").replace("str(D/'scene.mp4')","str(D/'fixed.mp4')")
(d/'curv'/'finish.py').write_text(s,encoding='utf8')
s=Path('tmp/desk-halves/finish.py').read_text(encoding='utf-8-sig').replace("d=Path('tmp/desk-halves')","d=Path('tmp/seam-audit/band')").replace('tmp/curv-travel/scene.mp4','tmp/seam-audit/curv/fixed.mp4')
a=s.index('# Sample the unobstructed');b=s.index('def paper(k):',a);s=s[:a]+"clean=pic(d/'f80.jpg')\n"+s[b:];a=s.index("if __name__=='__main__':");s=s[:a]+"encode('fixed.mp4',602,paper)\n";(d/'band'/'finish.py').write_text(s,encoding='utf8')
q=d/'inset';q.mkdir(exist_ok=True);s=Path('tmp/inset-swatch/encode.py').read_text(encoding='utf-8-sig').replace("d=Path('tmp/inset-swatch')","d=Path('tmp/seam-audit/inset')").replace('tmp/curv-travel/scene.mp4','tmp/seam-audit/curv/fixed.mp4').replace("encode('insert.mp4',411","encode('fixed.mp4',411")
(q/'finish.py').write_text(s,encoding='utf8')
