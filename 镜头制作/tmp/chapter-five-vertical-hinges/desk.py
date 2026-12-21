from pathlib import Path

work=Path(__file__).resolve().parent
base=(work.parent/'chapter-five-matched-motion/desk.html').read_text('utf8')
old='const a=map(railCenter(middleA,time)),b=map(railCenter(middleB,time));'
new='''const handoff=ease(k,deskIn+48,deskIn+176);
  const nativeTime=133.39900864035084+rate*(.085*(k+437)+.415*(k-555+75))/60;
  const phase=.074*(nativeTime-17-158)+.10-2*Math.PI;
  const right=yaw=>[Math.cos(yaw),0,-Math.sin(yaw)];
  const offset=mul(sub(right(railYaw),right(railYaw+phase)),2.53);
  function position(mid){
    const spinning=map(add([mid[0],-.12,mid[2]],offset)),restored=map(railCenter(mid,time));
    return add(spinning,mul(sub(restored,spinning),handoff));
  }
  const a=position(middleA),b=position(middleB);'''
assert base.count(old)==1
old_yaw='const yawA=railYaw+Math.PI,yawB=railYaw+.63*depart;'
new_yaw='const facing=railYaw+phase*(1-handoff),yawA=facing+Math.PI,yawB=facing+.63*depart;'
assert base.count(old_yaw)==1
(work/'desk.html').write_text(base.replace(old,new).replace(old_yaw,new_yaw),'utf8')
