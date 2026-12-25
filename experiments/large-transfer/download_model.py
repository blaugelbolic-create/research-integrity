import sys,pathlib,json,hashlib,subprocess
p=pathlib.Path(__file__).parent
m=json.load(open(p/'models.json'))[sys.argv[1]];dest=pathlib.Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
model=dest/m['file'];url='https://huggingface.co/'+m['repo']+'/resolve/'+m['revision']+'/'+m['file']
subprocess.run(['curl','-fLsS','--retry','2','--max-time','720',url,'-o',str(model)],check=True)
with model.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
assert h==m['sha256'],(h,m['sha256'])
print(h,model.stat().st_size,m['repo'],m['revision'],m['file'],flush=True)
(dest/'entry.txt').write_text(str(model))
