from pathlib import Path
d=Path('tmp/inset-swatch')
s=Path('tmp/desk-halves/finish.py').read_text(encoding='utf-8-sig')
a=s.index('# Sample the unobstructed');b=s.index('shadowCache=',a)
s=s[:a]+"""# Same input plate colour and BT.709 encode as the preceding curvature shot.
# Its Premiere PNG samples RGB (17, 22, 25), identical to the user's swatch.
background=np.full((h,w,3),(26,22,19),np.uint8)
"""+s[b:]
s=s.replace("d=Path('tmp/desk-halves')","d=Path('tmp/inset-swatch')").replace('mix(last,blur,','mix(last,background,')
s=s[:s.index("if __name__=='__main__':")]+"encode('insert.mp4',411,insert)\n"
(d/'encode.py').write_text(s,encoding='utf8')
