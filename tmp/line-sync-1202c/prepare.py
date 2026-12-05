from pathlib import Path
d=Path('tmp/line-sync-1202c')
s=Path('tmp/line-sync-1202b/build.py').read_text('utf-8-sig').replace('line-sync-1202b','line-sync-1202c').replace("helpers = (D/'read_caps.py').read_text('utf8')","helpers = (D/'read_caps.py').read_text('utf-8-sig')")
p=s.index('            nodes=paras[18]');q=s.index('            data=X.tostring',p)
s=s[:p]+'''            nodes=paras[11].xpath('./w:r/w:t',namespaces=ns)
            old=''.join(n.text or '' for n in nodes)
            ins=''.join(lines[165:169])
            anchor=caps[163]+caps[164]
            assert old.count(anchor)==1 and groups[10]==old.replace(anchor,caps[163]+ins+caps[164])
            where=old.index(anchor)+len(caps[163])
            for n in nodes:
                t=n.text or ''
                if where<=len(t):
                    n.text=t[:where]+ins+t[where:];break
                where-=len(t)
            assert ''.join(n.text or '' for n in nodes)==groups[10]
'''+s[q:]
s=s.replace('==[18]','==[11]')
p=s.index('assert first==402');q=s.index('root=X.fromstring',p)
s=s[:p]+'''assert first==164 and lines[:first]+lines[first+4:]==caps
# Recover fractional phase at the existing join from adjacent unchanged subtitle boundaries.
phase=[Fraction(i,46) for i in range(-23,23)]
acc=Fraction(0)
for j in range(first-1,first-21,-1):
    acc+=dur(caps[j])
    candidates=[f for f in phase if int(base+f-acc+Fraction(1,2))==int(rows[j][0])//T]
    if not candidates:break
    phase=candidates
shift=int(phase[len(phase)//2]+sum(map(dur,lines[first:first+4]))+Fraction(1,2))
assert len({int(f+sum(map(dur,lines[first:first+4]))+Fraction(1,2)) for f in phase})==1
'''+s[q:]
s=s.replace('len(refs)+25','len(refs)+4').replace('refs[402]','refs[first]').replace('acc=phase[0];last=base','acc=phase[len(phase)//2];last=base')
s=s.replace('acc+=dur(lines[i]);end=base+int(acc+Fraction(1,2))','''if i<first+4:
        acc+=dur(lines[i]);end=base+int(acc+Fraction(1,2))
    else:
        oldrow=rows[order[i]]
        assert int(oldrow[0])//T+shift==last
        end=int(oldrow[1])//T+shift''')
s=s.replace('[402,408,410,427,428]','[163,164,165,166,167,168]')
(d/'build.py').write_text(s,'utf8')
