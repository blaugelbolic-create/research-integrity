"""Audit-only text-equivalent duplicate removal after frozen evaluator rejected a repeated ID."""
import sys,json,hashlib,re,collections
from pathlib import Path
src,dst=sys.argv[1:]
assert hashlib.sha256(Path(src).read_bytes()).hexdigest()=="8bba350ef207f92f9d153e3b1651d90535586a157e444fe037756a8c1cb84f0f"
seen={};n=0
with open(dst,"w") as f:
    for l in Path(src).read_text().splitlines():
        r=json.loads(l)
        if r["id"] in seen:
            prev=seen[r["id"]]
            gold=lambda z:collections.Counter(z["meta"]["triples"][k] for k in set(re.findall(r"\bsent\d+\b",z["proof"])))
            assert r["hypothesis"]==prev["hypothesis"] and collections.Counter(r["meta"]["triples"].values())==collections.Counter(prev["meta"]["triples"].values()) and gold(r)==gold(prev), "non-equivalent duplicated identifier"
            n+=1; continue
        seen[r["id"]]=r
        f.write(l+"\n")
assert n==1 and len(seen)==339
print("Text-equivalent reordered duplicates removed:",n)
