// Project the actual furniture onto the room floor. Larger penumbrae belong
// to the higher surfaces; the lowest band is for the ferrules and desk feet.
// Atlas coordinates are the same as the triangle BVH, not screen coordinates.
function floorContact(gl,program,data,moving=false){
 const N=1024,span=52,scale=N/span;
 const map=document.createElement('canvas'),layer=document.createElement('canvas');
 map.width=map.height=layer.width=layer.height=N;
 const out=map.getContext('2d'),mask=layer.getContext('2d');
 out.fillStyle='#fff';out.fillRect(0,0,N,N);
 const theta=moving?-studioAngle:0;
 mask.setTransform(scale*Math.cos(theta),scale*Math.sin(theta),-scale*Math.sin(theta),scale*Math.cos(theta),N/2,N/2+(moving?8.35*scale:0));
 for(const [hi,radius,opacity] of [[18,1.6,.26],[6,.83,.21],[.34,.20,.55]]){
   mask.clearRect(-70,-70,140,140);
   for(let j=0;j<data.length;j+=36){
     if(Math.max(data[j+2],data[j+14],data[j+26])+8.84>hi)continue;
     const x=data[j],y=data[j+1],u=data[j+12],v=data[j+13],p=data[j+24],q=data[j+25];
     if(Math.abs((u-x)*(q-y)-(v-y)*(p-x))<.00004)continue;
     mask.beginPath();mask.moveTo(x,y);mask.lineTo(u,v);mask.lineTo(p,q);mask.fill();
   }
   out.filter='blur('+scale*radius+'px)';out.globalAlpha=opacity;out.drawImage(layer,0,0);
 }
 const slot=moving?8:7;gl.activeTexture(gl.TEXTURE0+slot);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
 gl.uniform1i(gl.getUniformLocation(program,moving?'seatContact':'floorContact'),slot);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.R8,gl.RED,gl.UNSIGNED_BYTE,map);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 gl.generateMipmap(gl.TEXTURE_2D);
}