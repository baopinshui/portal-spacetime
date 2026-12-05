from pathlib import Path
d=Path('tmp/desk-gates-approach');src=Path('tmp/desk-portal-light')
s=(src/'composite.js').read_text('utf8')
a=s.index('  function text(');b=s.index('  const geom=',a);s=s[:a]+s[b:]
a=s.index('  function project(');b=s.index('    if(layout.open',a)
s=s[:a]+'''  const initial=orbit(698),frames=190;
  const endEye=[-3.70,-9.5,3.05],endLook=[-3.27,-.9,1.25];
  function pointOnArc(start,end,bend,u){
    const bow=4*u*(1-u);
    return start.map((x,i)=>x+(end[i]-x)*u+bend[i]*bow);
  }
  window.renderFilm=f=>{
    const t=f/(frames-1);
    const u=t*t*t*(10+t*(-15+6*t));
    const view={eye:pointOnArc(initial.eye,endEye,[.24,-.22,.16],u),
                target:pointOnArc(initial.target,endLook,[0,0,.06],u),fov:initial.fov};
    // Carry the sweep velocity over the cut, then settle the apparatus during the approach.
    const x=Math.min(f/48,1);
    const j=382+48*(x-x*x*x+.5*x*x*x*x),layout=tableState(j);
    window.tableFrame=j;window.table=layout;window.abFrame=698;
'''+s[b:]
a=s.index('    if(fade===0)');s=s[:a]+"""    return film.toDataURL('image/jpeg',.971).split(',')[1];
  };
}
"""
(d/'composite.js').write_text(s,'utf8')
r=(src/'render.cjs').read_text('utf8').replace("path.join(dir,'desk.html')","path.resolve(dir,'../desk-portal-light/desk.html')").replace("['initial','prefix','factor','rest','delta']","[]").replace('[0,150,205,217,218,219,220,246,272,273,274,275,305,381]','[0,50,95,145,189]').replace('length:382','length:190')
(d/'render.cjs').write_text(r,'utf8')
