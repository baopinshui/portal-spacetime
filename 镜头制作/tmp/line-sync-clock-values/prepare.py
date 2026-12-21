from pathlib import Path
D=Path('tmp/line-sync-clock-values')
s=Path('tmp/line-sync-1202c/build.py').read_text('utf-8-sig').replace('line-sync-1202c','line-sync-clock-values')
i=s.index('            nodes=paras[11]');j=s.index('            data=X.tostring',i)
s=s[:i]+'''            nodes=paras[12].xpath('./w:r/w:t',namespaces=ns)
            old=''.join(n.text or '' for n in nodes)
            new=groups[11]
            assert old.replace(''.join(caps[193:196]),''.join(lines[194:198]),1)==new
            from bisect import bisect_right
            from itertools import accumulate
            starts=[0]+list(accumulate(len(n.text or '') for n in nodes))
            for op,a0,a1,b0,b1 in reversed(difflib.SequenceMatcher(None,old,new,autojunk=False).get_opcodes()):
                if op=='equal':continue
                idx=bisect_right(starts,a0)-1
                if a0==a1:
                    n=nodes[idx];x=a0-starts[idx];n.text=n.text[:x]+new[b0:b1]+n.text[x:]
                    continue
                for q in range(bisect_right(starts,a1-1)-1,idx-1,-1):
                    n=nodes[q];x=max(0,a0-starts[q]);y=min(starts[q+1],a1)-starts[q]
                    n.text=n.text[:x]+(new[b0:b1] if q==idx else '')+n.text[y:]
            assert ''.join(n.text or '' for n in nodes)==new
'''+s[j:]
s=s.replace('==[11]','==[12]')
s=s.replace('width=lambda',"""# Preserve the independently edited Premiere line before the target passage.
assert '审美来说' in lines[181] and '审美来说' in caps[181]
lines[181]=caps[181]
width=lambda""")
s=s.replace('assert first==164 and lines[:first]+lines[first+4:]==caps','assert first==193 and lines[first+4:]==caps[first+3:]')
i=s.index('shift=int(');j=s.index('root=X.fromstring',i)
s=s[:i]+'''shift=base+int(phase[len(phase)//2]+sum(map(dur,lines[first:first+4]))+Fraction(1,2))-int(rows[first+3][0])//T
'''+s[j:]
s=s.replace('len(refs)+4','len(refs)+1')
(D/'build.py').write_text(s,'utf8')
