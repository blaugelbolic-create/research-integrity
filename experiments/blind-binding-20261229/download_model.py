import json,pathlib,subprocess,hashlib,sys
base=pathlib.Path(__file__).parent
config=json.loads((base/'models.json').read_text())[sys.argv[1]]
dest=pathlib.Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
for info in config['files']:
 url='https://huggingface.co/'+config['repo']+'/resolve/'+config['revision']+'/'+info['name']
 path=dest/info['name']
 subprocess.run(['curl','-fLsS','--retry','2','--max-time','360',url,'-o',str(path)],check=True)
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 if h.hexdigest()!=info['sha256']:raise SystemExit('Model hash mismatch: '+info['name'])
 print(info['name'],h.hexdigest(),path.stat().st_size,flush=True)
(dest/'entry.txt').write_text(str(dest/config['files'][0]['name']))
