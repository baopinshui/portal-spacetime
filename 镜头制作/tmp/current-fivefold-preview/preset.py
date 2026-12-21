from pathlib import Path
import xml.etree.ElementTree as ET,base64
w=Path(__file__).resolve().parent
src=Path('D:/Adobe/Adobe Premiere Pro 2022/MediaIO/systempresets/4E49434B_48323634/00 - Match Source - High bitrate.epr')
r=ET.parse(src)
def param(key):return next(x for x in r.getroot() if x.findtext('ParamIdentifier')==key)
print([(e.findtext('ParamIdentifier'),e.findtext('ParamValue'),e.findtext('ParamArbData')) for e in r.getroot() if e.findtext('ParamIdentifier','') in ('ADBEVideoMatchSource','ADBEVideoFPS','ADBECaptionsExportOption','ADBEVideoWidth','ADBEVideoHeight')])
param('ADBEVideoMatchSource').find('ParamArbData').text=base64.b64encode(b'\0'*4).decode()
for k,val in [('ADBEVideoFPS','21168000000'),('ADBEVideoWidth','1920'),('ADBEVideoHeight','1080'),('ADBEVideoTargetBitrate','4.'),('ADBEVideoMaxBitrate','8.')]:
 x=param(k);x.find('ParamValue').text=val;x.find('ParamIsDisabled').text='false'
r.find('DoAudio').text='false'
for mode in [2,1,0]:
 param('ADBECaptionsExportOption').find('ParamValue').text=str(mode)
 r.write(w/f'preview-{mode}.epr',encoding='utf-8',xml_declaration=True)
