import copy, gzip, hashlib, json, pathlib, sys
from rie.archive_bundle import pack, unpack, parse, verify_batch
from rie.local_model import sha, canonical

root = pathlib.Path(sys.argv[1])
expected = json.loads(pathlib.Path(__file__).with_name("manifest.json").read_text())
files = {p.parent.name: p for p in root.rglob("receipt.json")}
assert len(files) == len(expected) and set(files) == set(expected), (set(files)-set(expected),set(expected)-set(files))
batches = []
for name, meta in sorted(expected.items()):
    raw = files[name].read_bytes()
    assert hashlib.sha256(raw).hexdigest() == meta["sha256"], name
    b = parse(raw)
    assert len(b["responses"]) == meta["count"]
    verify_batch(b)
    batches.append(b)
bundle = pack(batches)
restored = unpack(parse(canonical(bundle)), bundle["bundle_sha256"])
assert {sha(b):canonical(b) for b in batches} == {h:canonical(b) for h,b in restored.items()}
assert pack(batches+batches) == bundle
# Mutations intentionally recompute the OUTER hash; inner references must still refuse them.
def rehash(b):
    b["bundle_sha256"] = sha({k:v for k,v in b.items() if k!="bundle_sha256"})
    return b
def reject(edit, seal=True):
    x=copy.deepcopy(bundle); edit(x)
    try: unpack(rehash(x) if seal else x)
    except (ValueError,KeyError,TypeError): return
    raise AssertionError("tampering accepted")
p=next(iter(bundle["plans"])); r=next(iter(bundle["receipts"])); bh=next(iter(bundle["batches"]))
reject(lambda x:x["plans"].pop(p))
reject(lambda x:x["receipts"].pop(r))
reject(lambda x:x["plans"].__setitem__(p,x["plans"][p]+" "))
reject(lambda x:x["receipts"].__setitem__(r,x["receipts"][r]+" "))
reject(lambda x:x["batches"][bh]["receipts"].reverse())
reject(lambda x:x["batches"][bh]["receipts"].pop())
reject(lambda x:x["batches"][bh].__setitem__("envelope",x["batches"][bh]["envelope"]+" "))
reject(lambda x:x["batches"].pop(bh))
reject(lambda x:x.__setitem__("format","wrong"),False)
try: unpack(bundle,"0"*64)
except ValueError: pass
else: raise AssertionError("external hash ignored")
# Same original and no duplicated full plan for each answer. Canonical encoding is the unit.
old = sum(len(canonical(b["plan"]))+len(canonical(r)) for b in batches for r in b["responses"])
new = len(canonical(bundle))
new_gzip = len(gzip.compress(canonical(bundle),mtime=0))
result = {"batches":len(batches),"responses":sum(len(b["responses"]) for b in batches),
          "complete":sum(b["completed"] for b in batches),"plans":len(bundle["plans"]),
          "receipt_blobs":len(bundle["receipts"]),"old_repeated_plan_bytes":old,
          "bundle_bytes":new,"gzip_bytes":new_gzip,"saving_percent":round(100*(1-new/old),2),
          "adversarial_rejections":10,"canonical_roundtrip":True,"duplicate_idempotent":True,
          "bundle_sha256":bundle["bundle_sha256"]}
assert result["responses"]==464 and result["complete"]==462
out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
(out/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
(out/"bundle.json.gz").write_bytes(gzip.compress(canonical(bundle),mtime=0))
print(json.dumps(result,indent=2))
