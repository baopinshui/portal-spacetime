from pathlib import Path
p=Path('tmp/cone-cutout/patch.js')
s=p.read_text('utf8')
i=s.index('      const diffuse=');j=s.index('\n    }));',i)
s=s[:i]+'''      // Carry the blue/orange pigment with the original material point.
      const face=Math.abs(g)<=pi/2, v=face?r*Math.sin(g):Math.sign(g)*r;
      const radius=meridian(v,1)[0],be=pi/2-(Math.abs(g)-pi/2)/k;
      const y=face?radius:radius*Math.sin(be),outside=face?0:Math.max(0,radius*Math.cos(be));
      const blue=.5-.5*y/Math.max(.000001,Math.hypot(y,outside));
      const tone=[.964,.658,.356].map((x,i)=>mix(x,[.329,.617,.943][i],blue));
      const light=.97+.03*Math.abs(dot(normal,unit([.30,.50,.80])));
      return [project(p),tone.map(x=>x*light),[j/rows,g/(2*half)]];'''+s[j:]
s=s.replace('for(const g of [-half,half])addLine','for(const g of [-half,half])addLine').replace('addLine(points,10,[.40,.18,.025],.0008);addLine(points,6.3,[1.,.61,.09]', 'addLine(points,9,[.32,.19,.065],.0008);addLine(points,5.1,[1.,.91,.59]')
p.write_text(s,'utf8')
