const fs=require('node:fs');
for(const p of ['studio/core.js','embedding/paper-film.js'])eval(fs.readFileSync(p,'utf8'));
const out='tmp/paper-grid/paper-camera.json',g=PortalPaperFilm.geometry({R:1.55,h:.41,a:1}),track=PortalPaperFilm.cameraTrack(g,16/9);
fs.writeFileSync(out,JSON.stringify(Array.from({length:3240},(_,i)=>[track(i/3240),PortalPaperFilm.animation(g,i/60)])));
