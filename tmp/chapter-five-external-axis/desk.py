from pathlib import Path

w=Path(__file__).resolve().parent
prior=w.parent/'chapter-five-matched-motion'
s=(prior/'desk.html').read_text('utf8')
i=s.index('<script>window.drawDeskDoors=')
prefix,rig=s[:i],s[i:]

def swap(old,new):
    global rig
    assert old in rig,old
    rig=rig.replace(old,new)

swap('uniform vec3 eye,camRight','uniform vec3 rimUp;uniform vec3 eye,camRight')
swap('disk.y*Z','disk.y*rimUp')
swap("axisZ W rimAxis axisDir morph","axisZ W rimAxis rimUp axisDir morph")
swap('function rimShadow(c,axis)','function rimShadow(c,axis,vertical)')
swap('mul(Z,radius*Math.sin(a))','mul(vertical,radius*Math.sin(a))')
swap('const axes=yaw.map(a=>rot([1,0,0],a+theta));','''const axes=yaw.map(a=>rot(deskTilt(rot([1,0,0],a)),theta));
    const vertical=rot(deskTilt(Z),theta);
    gl.uniform3fv(loc.rimUp,vertical);''')
swap('rimShadow(world(centers[i]),axes[i]);','rimShadow(world(centers[i]),axes[i],vertical);')
swap('normal=[-Math.sin(yaw[j]),Math.cos(yaw[j]),0];','normal=deskTilt([-Math.sin(yaw[j]),Math.cos(yaw[j]),0]);')
swap('window.drawDeskDoors=(()=>{','''window.deskAngle=0;
function deskTilt(v) {
  const d=[10.210881,4.978166,0],L=Math.hypot(...d);
  const x=d[0]/L,y=d[1]/L,ang=window.deskAngle,co=Math.cos(ang),si=Math.sin(ang),along=x*v[0]+y*v[1];
  return [v[0]*co+y*v[2]*si+x*along*(1-co),v[1]*co-x*v[2]*si+y*along*(1-co),v[2]*co+(x*v[1]-y*v[0])*si];
}
window.drawDeskDoors=(()=>{''')
swap('const a=map(railCenter(middleA,time)),b=map(railCenter(middleB,time));','''const soft=ease(k,deskIn+48,deskIn+176);
  // On entering the schematic both mouths are at the same optical phase.
  const nativeTime=133.39900864035084+rate*(.085*(k+437)+.415*(k-555+75))/60;
  const angle=.085*(nativeTime-17-158)-.12-2*Math.PI;
  window.deskAngle=angle;
  const vertical=deskTilt([0,0,1]),orbit=mul(sub([0,0,1],vertical),2.65*unit);
  window.deskAngle=angle*(1-soft);
  const place=mid=>{const start=add(map([mid[0],-.12,mid[2]]),orbit),settled=map(railCenter(mid,time));
    return add(start,mul(sub(settled,start),soft));};
  const a=place(middleA),b=place(middleB);''')
(w/'desk.html').write_text(prefix+rig,'utf8')
