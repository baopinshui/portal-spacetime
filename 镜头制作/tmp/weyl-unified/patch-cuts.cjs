// Isolated in-memory check: a ray leaving both half spaces of a cap
// cannot hit its own cylinder. This is a strict sign test, no epsilon.
module.exports=(s,m)=>s.replaceAll('int last=lastBank==m?lastPiece:0;',`int last=lastBank==m?lastPiece:0;
 if(last==5&&C.x*D.w>max(0.,D.x))return FAR;`)
