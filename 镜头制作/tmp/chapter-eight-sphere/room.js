  // The workstation's +y is radial. The chair is behind this close view.
  const D=ROOM_PLACEMENT;
  const N=640,unitAngle=2*Math.PI/N;
  function roomPoint(r,i,z,id){
    const phi=i*unitAngle;
    const a=phi-D.bearing*Math.PI/180;
    const xyz=[-r*Math.sin(a)/D.unit,(r*Math.cos(a)-D.radius)/D.unit,z/D.unit-8.84];
    data.push(...scene(xyz),r*Math.cos(phi),r*Math.sin(phi),z,0,0,1,1,1,id);
  }
  for(let i=0;i<N;i++){
    for(const [r,kind] of [[9,20],[1,21]]){
      for(const [j,z] of [[i,0],[i+1,0],[i+1,8],[i,0],[i+1,8],[i,8]])roomPoint(r,j,z,kind);
    }
    for(const [z,kind] of [[0,22],[8,23]]){
      for(const [r,j] of [[1,i],[9,i],[9,i+1],[1,i],[9,i+1],[1,i+1]])roomPoint(r,j,z,kind);
    }
  }