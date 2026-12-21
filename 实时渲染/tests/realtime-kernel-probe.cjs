// Diagnostic constant propagation, never a production shader variant.
const fs=require('fs');let html=fs.readFileSync('portal_realtime_v3_3.html','utf8');
html=html.replace(/(<script id="[^"]+" type="x-shader[^>]*>)([\s\S]*?)(<\/script>)/g,(_,a,s,b)=>{
 s=s.replace(/uProperPairs\[(?:pair|rayPair)\]/g,'0').replace(/uProperRanges\[m\]\.y/g,'1.');return a+s+b;
});
fs.writeFileSync('tests/artifacts/realtime-static-constant.html',html);
