// Integer clock faces used in the four-clock film sequence.
module.exports = function integerDial(html) {
  const begin = 'float rounded=floor(abs(reading)*10.+.5)/10.;';
  const end = 'if(abs(reading)>9999999.)';
  const pattern = new RegExp(begin.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '[\\s\\S]*?(?=  if\\(abs\\(reading\\)>9999999\\.\\))', 'g');
  if (!html.includes(begin) || !html.includes(end)) throw Error('Clock shader is missing');
  return html.replace(pattern, `int ticks=int(min(floor(abs(reading)/24.),9999999.));
  const int powers[7]=int[7](1,10,100,1000,10000,100000,1000000);
  int digits=1+int(ticks>=10)+int(ticks>=100)+int(ticks>=1000)
              +int(ticks>=10000)+int(ticks>=100000)+int(ticks>=1000000);
  int cells=digits+1;
  float horizontal=(uv.x/panel.x*.5+.5)*float(cells);
  int cell=int(floor(horizontal));
  vec2 guv=vec2(fract(horizontal),(uv.y/.33*.5+.5));
  if(guv.y<0.||guv.y>1.||cell<0||cell>=cells)return c;
  float aa=clamp(footprint/max(min(h.x,min(h.y,h.z)),1.e-6)*float(cells),.012,.18),ink=0.;
  if(cell==0){
    ink=segmentGlyph(guv,64,aa);
    if(reading>=0.){float d=max(abs(guv.x-.5)-.045,abs(guv.y-.5)-.20);ink=max(ink,1.-smoothstep(-aa,aa,d));}
  }else{
    ink=segmentGlyph(guv,digitMask((ticks/powers[digits-cell])%10),aa);
  }
`);
};
