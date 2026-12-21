(function(root){
'use strict';
// Roll belongs to the mouth frame. Legacy twist values are always ignored.
function normalize(value={}){
  const handedness=value.handedness??'preserve';
  if(!['flip','preserve'].includes(handedness))throw Error('手性须为 flip 或 preserve。');
  return {twist:0,handedness};
}
function normalizeScene(scene){
  if(!scene?.mouths)return scene;
  return {...scene,mouths:scene.mouths.map(m=>m?.gluing===undefined?m:{...m,gluing:normalize(m.gluing)})};
}
function forMouth(mouths,index){return index%2?normalize(mouths[index-1].gluing):null;}
// The throat map already reverses the normal. This reflection is its own
// inverse; epsilon=-1 makes the complete traversal preserve handedness.
function vector(v,setting,inverse=false){
  if(!setting)return v.slice();
  return [setting.handedness==='preserve'?-v[0]:v[0],v[1],v[2]];
}
function four(v,setting,inverse=false){return [v[0],...vector(v.slice(1),setting,inverse)];}
function rotate(v,rotation,cycles){
  if(!rotation||!rotation[3]||!cycles)return v.slice();
  const [x,y,z,angle]=rotation,a=(cycles*angle)%(2*Math.PI),c=Math.cos(a),s=Math.sin(a),d=x*v[0]+y*v[1]+z*v[2];
  return [v[0]*c+(y*v[2]-z*v[1])*s+x*d*(1-c),v[1]*c+(z*v[0]-x*v[2])*s+y*d*(1-c),v[2]*c+(x*v[1]-y*v[0])*s+z*d*(1-c)];
}
function repeatFrame(E,rotation,cycles){
  return [[1,0,0],[0,1,0],[0,0,1]].map(axis=>{
    const q=rotate(axis,rotation,cycles);return E[0].map((_,j)=>q[0]*E[0][j]+q[1]*E[1][j]+q[2]*E[2][j]);
  });
}
root.PortalGluing={normalize,normalizeScene,forMouth,vector,four,rotate,repeatFrame};
})(typeof globalThis!=='undefined'?globalThis:window);
