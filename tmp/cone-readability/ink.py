from pathlib import Path
p=Path('tmp/cone-readability/patch.js')
s=p.read_text('utf8')
s=s.replace('    const draw=smooth(n,89,137);','''    // The cross-sections follow material coordinates; they turn with the lifted piece.
    for(const v of [.38,.70]){
      addLine(angles.map(g=>surface(R0*v,g)),1.8,[.45,.42,.37],.00031);
    }
    for(const g of [-half*.78,-half*.4,0,half*.4,half*.78]){
      addLine(Array.from({length:25},(_,i)=>surface(R0*i/24,g)),1.8,[.45,.42,.37],.00030);
    }
    const draw=smooth(n,89,137);''')
s=s.replace('    const dashEnd=verts.length/9;', '''    for(let j=0;j<44;j+=2){
      const arc=Array.from({length:6},(_,i)=>surface(R0,-half+2*half*(j+i/5)/44));
      addLine(arc,2.8,[.43,.38,.36],.0010);
    }
    const dashEnd=verts.length/9;''')
s=s.replace('addLine(points,9,[.32,.19,.065]','addLine(points,11,[.26,.14,.045]').replace('addLine(points,5.1,[1.,.91,.59]','addLine(points,6.2,[1.,.94,.67]')
p.write_text(s,'utf8')
