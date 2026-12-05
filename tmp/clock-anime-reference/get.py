from pathlib import Path
import requests,re,html,concurrent.futures
p=Path('tmp/clock-anime-reference')
urls={'roof':'https://tenor.com/view/the-world-time-stop-jojo-dio-gif-22198358','knife':'https://tenor.com/view/dio-stop-time-gif-27139299','joseph':'https://tenor.com/view/jojos-bizarre-adventure-stardust-crusaders-jojo-joseph-joestar-time-stop-gif-18062830'}
def one(row):
 key,url=row
 try:
  s=requests.get(url,timeout=12);print(key,s.status_code);s.raise_for_status()
  gifs=re.findall(r'https://media[0-9]*\.tenor\.com/[^"\s<>]+?\.gif',html.unescape(s.text))
  if not gifs:print('no gif',key);return
  dest=requests.get(gifs[0],timeout=18);dest.raise_for_status();(p/(key+'.gif')).write_bytes(dest.content);print(key,gifs[0],len(dest.content))
 except Exception as e:print(key,str(e)[:350])
with concurrent.futures.ThreadPoolExecutor() as ex:list(ex.map(one,urls.items()))
