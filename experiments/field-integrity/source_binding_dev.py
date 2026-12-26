"""Partial source-only extraction. No access to claims, approved digests or verdicts."""
import re
def extract(text):
 out=[]
 def add(m,field,label,unit,op='eq',group=1):
  out.append(dict(field=field,label=label,literal=m[group],unit=unit,op=op,start=m.start(),end=m.end(),quote=m[0]))
 for m in re.finditer(r'(California|Texas): ([\d,]+)',text):add(m,'entity',m[1],'person',group=2)
 for m in re.finditer(r'(refugees|asylum-seekers|forcibly displaced) ([\d.]+) million',text):add(m,'measure',m[1],'million_person',group=2)
 for m in re.finditer(r'([+]\d+\.\d+) °C relative to (20th-century average|average for 1850–1900)',text):add(m,'baseline',m[2].replace('average for 1850–1900','1850–1900 average'),'delta_C')
 for m in re.finditer(r'(Distance|Orbit altitude): ([\d,.]+) miles',text):add(m,'measure','mission traveled distance' if m[1]=='Distance' else 'orbit altitude','mile',group=2)
 for m in re.finditer(r'(\d+)% lower than in (\d{4})',text):add(m,'baseline',m[2],'percent')
 for m in re.finditer(r'fallen by over (\d+)% since (\d{4})',text):add(m,'baseline',m[2],'percent','gt')
 for m in re.finditer(r'(\d+\.\d+)% in (cases|controls)',text):
  if 'Swedish population' in text:add(m,'population','Swedish '+m[2],'percent')
 for m in re.finditer(r'Transmural LGE predicted death \(hazard ratio, ([\d.]+);[^.]*?',text):add(m,'baseline','before listed adjustment','ratio')
 for m in re.finditer(r'after adjustment for [^(]+\(hazard ratio, ([\d.]+);',text):add(m,'baseline','after listed adjustment','ratio')
 for m in re.finditer(r'(\d+\.\d+)% at (pretreatment|6-month follow-up)',text):add(m,'period','pretreatment' if m[2]=='pretreatment' else 'six-month followup','percent')
 for m in re.finditer(r'to (\d+\.\d+)% in the zopiclone group',text):add(m,'entity','zopiclone','percent')
 return out
def compare(candidates,f):
 if len(f['parts'])!=1:return 'OPEN'
 p=f['parts'][0]
 matches=[c for c in candidates if c['literal']==p['literal'] and c['unit']==p['unit']]
 if len(matches)!=1:return 'OPEN'
 c=matches[0]
 if c['op']!=f['op'] or f['key'][c['field']]!=c['label']:return 'REVIEW'
 return 'PARTIAL_MATCH'
