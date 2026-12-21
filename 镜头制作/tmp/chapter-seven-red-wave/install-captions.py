import gzip,os,shutil


from pathlib import Path


from lxml import etree as X


w=Path('tmp/chapter-seven-red-wave'); p=Path('剪辑/传送门.prproj')


def read(path):return X.fromstring(gzip.decompress(path.read_bytes()))


a,b,n=map(read,[w/('before-'+p.name),p,w/'staged.prproj'])


for tag in ['MZ.EditLine','MZ.BuildVersion.Modified']:


 for x,y,z in zip(a.findall('.//'+tag),b.findall('.//'+tag),n.findall('.//'+tag)):


  x.text=y.text;z.text=y.text


if X.tostring(a)!=X.tostring(b):


 print([(x.tag,x.get('ObjectID')) for x,y in zip(a,b) if X.tostring(x)!=X.tostring(y)][:15]);raise ValueError('Project changed')


shutil.copy2(p,w/'on-close.prproj')


stage=w/'install.prproj';stage.write_bytes(gzip.compress(X.tostring(n,encoding='UTF-8',xml_declaration=True),mtime=0));os.replace(stage,p);print('Installed')


