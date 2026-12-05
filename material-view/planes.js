function materialPlanes(points){
 const count=points.length/24, out=new Float32Array(count*36);
 for(let tri=0;tri<count;tri++)for(let part=0;part<3;part++){
  const a=tri*24, top=a+12, base=a+4*(2-part), dt=points[top+3]-points[a+3];
  if(!(dt>0))continue;
  // The spanning vectors in each simplex lie in constant-time slices.
  const e0=part===2?top:a, e1=e0+4;
  const f0=part===0?a:part===1?top+4:top, f1=part===0?a+8:top+8;
  const ex=points[e1]-points[e0],ey=points[e1+1]-points[e0+1],ez=points[e1+2]-points[e0+2];
  const fx=points[f1]-points[f0],fy=points[f1+1]-points[f0+1],fz=points[f1+2]-points[f0+2];
  const nx=ey*fz-ez*fy,ny=ez*fx-ex*fz,nz=ex*fy-ey*fx;
  const n2=nx*nx+ny*ny+nz*nz;if(!(n2>1e-30))continue;
  const vx=(points[base+12]-points[base])/dt,vy=(points[base+13]-points[base+1])/dt,vz=(points[base+14]-points[base+2])/dt;
  let offset=36*tri+part*12;
  function covector(x,y,z){out[offset++]=x;out[offset++]=y;out[offset++]=z;out[offset++]=-(vx*x+vy*y+vz*z);}
  const length=Math.sqrt(n2);
  covector(nx/length,ny/length,nz/length);
  covector((fy*nz-fz*ny)/n2,(fz*nx-fx*nz)/n2,(fx*ny-fy*nx)/n2);
  covector((ny*ez-nz*ey)/n2,(nz*ex-nx*ez)/n2,(nx*ey-ny*ex)/n2);
 }
 return out;
}
// Bounds at both ends of each leaf. A fixed-time slice of any simplex is a
// convex combination of its lower and upper faces, even at fracture seams.
function materialLeafBounds(points,tree){
 const bounds=new Float32Array(tree.length);
 for(let at=0;at<tree.length;at+=12){
  const count=tree[at+9];if(!count)continue;
  const start=tree[at+8];
  for(let side=0;side<2;side++){
   const box=at+side*6;for(let j=0;j<3;j++){bounds[box+j]=Infinity;bounds[box+3+j]=-Infinity;}
   for(let tri=start;tri<start+count;tri++)for(let k=0;k<3;k++){
    const v=24*tri+side*12+4*k;
    for(let j=0;j<3;j++){bounds[box+j]=Math.min(bounds[box+j],points[v+j]);bounds[box+3+j]=Math.max(bounds[box+3+j],points[v+j]);}
   }
  }
 }
 return bounds;
}
