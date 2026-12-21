from audit import *
delivered=json.loads((w.parent/'film-parameter-overlay/delivered.json').read_text('utf8'))['list']
frames_to_check=[29672,29723,29765,30302,31470,33040,33122,41440,43031,43310,43998,44532,53880,56225]
sheet=Image.new('RGB',(3*450,((len(frames_to_check)+2)//3)*252))
for j,n in enumerate(frames_to_check):
 rows=[r for r in delivered if r['a']<=n<r['b'] and r['enabled']]
 scene=Image.new('RGBA',(1920,1080))
 for r in rows:
  f=r['ip']+(n-r['a'])*(r['op']-r['ip'])/(r['b']-r['a'])
  args=[ff,'-v','error','-ss',f'{f/60:.7f}','-i',r['path'],'-frames:v','1','-f','image2pipe','-vcodec','png','-']
  import io
  im=Image.open(io.BytesIO(sp.check_output(args))).convert('RGBA')
  pos=r['effects'][1][1][0][1]
  scene.alpha_composite(im,(round(1920*pos[0]-im.width/2),round(1080*pos[1]-im.height/2)))
 if n==29765:scene.crop((0,0,1152,720)).convert('RGB').save(w/'08分16秒05帧_侧标位置.jpg',quality=96)
 v=scene.convert('RGB').resize((450,252));d=ImageDraw.Draw(v);d.text((380,230),tc(n),font=font,fill='white',stroke_width=1,stroke_fill='black')
 sheet.paste(v,(450*(j%3),252*(j//3)))
sheet.save(w/'verification.jpg',quality=92)
