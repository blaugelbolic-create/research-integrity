# SPDX-License-Identifier: AGPL-3.0-or-later
"""Only previously capped responses; preserve and compare exact token prefixes."""
import pathlib,json,hashlib
from prior_plan import create
HERE=pathlib.Path(__file__).parent
create()
b=(HERE/'plan.json').read_bytes();assert hashlib.sha256(b).hexdigest()=='01454dcd315915529714e62b6a26ab1e4576221fe86eb3b508b2d59d79b955f4'
old={r['call_id']:r for r in json.loads(b)['calls']}
out=[]
for x in json.loads((HERE/'selection.json').read_text()):
 r=old[x['call_id']];assert r['mode'] in ('free','reason')
 out.append({**r,**x})
assert len(out)==70 and len({(r['model'],r['call_id']) for r in out})==70
(HERE/'plan.json').write_text(json.dumps({'calls':out},sort_keys=True,ensure_ascii=False,indent=2)+'\n')
print('70 exact previous capped inputs')
