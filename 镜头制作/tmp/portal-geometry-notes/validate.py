from pathlib import Path
import re,sys,collections,subprocess
from markdown_it import MarkdownIt
from mdit_py_plugins.dollarmath import dollarmath_plugin
base=Path(__file__).resolve().parent
p=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else base/'完整稿.md'
md=MarkdownIt('commonmark').enable('table').use(dollarmath_plugin)
s=p.read_text(encoding='utf-8')
tokens=md.parse(s)
counts=collections.Counter(t.type for t in tokens)
inline=[t for parent in tokens for t in (parent.children or [])]
eq=[t.content for t in tokens if t.type=='math_block']
ieq=[t.content for t in inline if t.type=='math_inline']
print(p,len(s),counts,collections.Counter(t.type for t in inline))
assert len(eq)==s.count('$$')//2, len(eq)
assert len(ieq)==(s.count('$')-4*len(eq))//2,[t.content for t in inline if t.type=='text' and '$' in t.content]
assert not re.search(r'[：；;\uFFFD]',s)
for t in inline:
 if t.type=='link_open':
  h=t.attrs['href']
  from urllib.parse import unquote
  if h.startswith('#'):assert '\n## '+unquote(h[1:])+'\n' in s
  else:assert (Path.cwd()/unquote(h)).exists()
assert not counts['code_block'] and not counts['fence']
tex=r'''\documentclass[UTF8,10pt,fontset=fandol]{ctexart}
\usepackage[paperwidth=176mm,paperheight=260mm,left=13mm,right=13mm,top=12mm,bottom=15mm]{geometry}
\usepackage{amsmath,amssymb,bm,mathtools}
\newsavebox{\checkeq}
\begin{document}
'''
for k,t in enumerate(eq):
 assert t.count('{')==t.count('}'),t
 tex+=r'\setbox0=\hbox{$\displaystyle '+t.strip()+r'$}\typeout{EQ-'+str(k+1)+r' WIDTH=\the\wd0}'+'\n'
 tex+=r'\noindent\textbf{'+str(k+1)+r'}\[\displaystyle '+t.strip()+r'\]'+'\n'
tex+=r'\clearpage'+'\n'
for k,t in enumerate(ieq):
 assert t.count('{')==t.count('}'),t
 tex+=r'\noindent\textbf{'+str(k+1)+r'} $'+t+r'$\quad'+'\n'
tex+='\\end{document}\n'
(base/'formulas.tex').write_text(tex,encoding='utf-8')
res=subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error','formulas.tex'],cwd=base,capture_output=True)
out=res.stdout.decode('utf-8',errors='replace')
if res.returncode:print(out[-1600:]);sys.exit(1)
widths={int(k):float(w) for k,w in re.findall(r'EQ-(\d+) WIDTH=([\d.]+)pt',out)}
print('math blocks, inline',len(eq),len(ieq),'widest',sorted(widths.items(),key=lambda z:-z[1])[:7])
for k,v in widths.items():
 if v>338:print('long',k,round(v),eq[k-1][:380])
print('TeX warnings',[l for l in out.splitlines() if 'Overfull' in l or 'Missing character' in l][:10])
print('Final sections:',[tokens[j+1].content for j,t in enumerate(tokens) if t.type=='heading_open' and t.tag=='h2'])
print('Display end',out[-175:])
