"""Create reusable source-linked context from pinned public Lean and existing diagnostics.
Lexical reference candidates are not kernel dependencies. No model inference here.
"""
import json, pathlib, re, hashlib, subprocess, collections
root=pathlib.Path("public-lean")
pin="58ae95b6f96af6f7955a19b6ef8699cb4f520ec0"
assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==pin
out=pathlib.Path("research-dossier");out.mkdir(exist_ok=True)
def load_one(name):
    files=list(pathlib.Path("inputs").rglob(name))
    assert len(files)==1,(name,files)
    return json.loads(files[0].read_text())
packet=load_one("packet.json");review=load_one("model-review.json");decision=load_one("decision.json")
assert packet["revision"]==pin and review["source_revision"]==pin
# Preserve the explicitly witnessed evidence packet separately, byte-derived hashes
# are checked against the actual pinned source files.
for name,d in packet["declarations"].items():
    path=root/d["path"]
    assert hashlib.sha256(path.read_bytes()).hexdigest()==d["sha256"],name
    first,last=d["lines"]
    excerpt="\n".join(path.read_text().splitlines()[first-1:last])
    assert excerpt.strip()==d["source"].strip(),name
for edge in packet["edges"]:
    d=packet["declarations"][edge["consumer"]]
    lines=(root/d["path"]).read_text().splitlines()
    for line in edge["lines"]:
        assert re.search(r"\b"+re.escape(edge["supplier"])+r"\b",lines[line-1]),edge
# Heuristic source inventory. Preserve original lines, mask nested block comments,
# line comments and strings for reference scanning. Not a complete Lean parser.
def mask(s):
    buf=list(s);i=0;depth=0;quoted=False
    def blank(j):
        if buf[j]!="\n":buf[j]=" "
    while i<len(s):
        if depth:
            if s.startswith("/-",i):
                blank(i);blank(i+1);depth+=1;i+=2
            elif s.startswith("-/",i):
                blank(i);blank(i+1);depth-=1;i+=2
            else:blank(i);i+=1
        elif quoted:
            ch=s[i];blank(i);i+=1
            if ch=="\\" and i<len(s):blank(i);i+=1
            elif ch=='"':quoted=False
        elif s.startswith("/-",i):
            blank(i);blank(i+1);depth=1;i+=2
        elif s.startswith("--",i):
            while i<len(s) and s[i]!="\n":blank(i);i+=1
        elif s[i]=='"':
            blank(i);quoted=True;i+=1
        else:i+=1
    return "".join(buf)
decl_re=re.compile(r"(?m)^[ \t]*(?:(?:private|protected|noncomputable|unsafe|local|partial)\s+)*(?:theorem|lemma|def|abbrev|opaque)\s+([\w'.]+)")
# Unique lexical identifiers only. Ambiguous names excluded rather than guessed.
records=[];sources={}
for path in sorted((root/"extensions").rglob("*.lean")):
    text=path.read_text(); clean=mask(text); rel=str(path.relative_to(root))
    sources[rel]=hashlib.sha256(path.read_bytes()).hexdigest()
    mm=list(decl_re.finditer(clean))
    for j,m in enumerate(mm):
        end=mm[j+1].start() if j+1<len(mm) else len(clean)
        records.append({"id":f"{rel}:{m.group(1)}:{text[:m.start()].count(chr(10))+1}","name":m.group(1),"short":m.group(1).split(".")[-1],"path":rel,"line":text[:m.start()].count("\n")+1,"body":clean[m.end():end],"body_start":text[:m.end()].count("\n")+1})
assert records
lookup=collections.defaultdict(list)
for d in records:lookup[d["short"]].append(d)
unique={k:v[0] for k,v in lookup.items() if len(v)==1 and len(k)>=5}
ref_re=re.compile(r"(?<![\w'])("+"|".join(re.escape(k) for k in sorted(unique,key=len,reverse=True))+r")(?![\w'])")
candidates=[]
for d in records:
    seen={}
    for m in ref_re.finditer(d["body"]):
        supplier=unique[m.group(1)]
        if supplier["id"]==d["id"]:continue
        line=d["body_start"]+d["body"][:m.start()].count("\n")
        seen.setdefault(supplier["id"],[]).append(line)
    for k,lines in seen.items():
        candidates.append({"supplier":k,"consumer":d["id"],"lines":sorted(set(lines)),"kind":"lexical candidate only"})
inventory={"source_revision":pin,"source_hashes":sources,"declarations":[{k:v for k,v in d.items() if k not in ("body","body_start")} for d in records],"candidate_references":candidates,"ambiguous_short_names":sorted(k for k,v in lookup.items() if len(v)>1),"limitations":"Heuristic scan of public extensions only. May include false positives and miss dependencies, namespaces, attributed declarations and generated terms. Not Lean elaboration. Do not treat candidates as verified proof edges."}
(out/"source-inventory.json").write_text(json.dumps(inventory,ensure_ascii=False,indent=2))
(out/"verified-reference-seed.json").write_text(json.dumps(packet,ensure_ascii=False,indent=2))
(out/"diagnostic-decision.json").write_text(json.dumps(decision,ensure_ascii=False,indent=2))
(out/"source-model-review.json").write_text(json.dumps(review,ensure_ascii=False,indent=2))
metrics={}
for arm in sorted({r["arm"] for r in review["records"]}):
    rr=[r for r in review["records"] if r["arm"]==arm]
    metrics[arm]={"correct_first_word":sum(r["correct_first_word"] for r in rr),"n":len(rr)}
summary={"source_revision":pin,"files":len(sources),"lexical_declarations":len(records),"candidate_references":len(candidates),"ambiguous_short_names":len(inventory["ambiguous_short_names"]),"explicit_source_references":len(packet["edges"]),"retained_declarations":len(packet["declarations"]),"source_experiment":metrics,"next_obligations":packet["open_obligations"],"decision":"Keep the full source inventory, independently review candidate references, and use deterministic closure for verified relations. Use Lophius for unresolved interpretations, not graph traversal. Do not call this a proof or efficacy certificate."}
(out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))
lines=["# Reusable research context","",f"Public Lean revision: {pin}","",f"Source inventory: {len(sources)} files, {len(records)} lexical declarations, {len(candidates)} candidate references. These are not verified dependencies.","", "## Verified-by-source references (not a kernel dependency audit)"]
for e in packet["edges"]:
    lines.append(f"- {e['supplier']} -> {e['consumer']}; {packet['declarations'][e['consumer']]['url']}")
lines+=["","## Central unresolved obligations"]+["- "+s for s in packet["open_obligations"]]
lines+=["","## Research procedure","- Read the actual theorem statements and hypotheses; resolve candidate edges against proof sources or a Lean kernel dependency export.","- Preserve prior verified statements; review consequences in both directions. Do not infer falsehood of a theorem from a failed proof route.","- Prefer deterministic closure of established edges; reserve model computation for open interpretation and new proof hypotheses.","- A model answer, CI pass, or matching hash is not independent proof of a new claim.","","## Existing experiment","First-word accuracy: "+json.dumps(metrics)+". Justifications still need independent review.","","## Scope","This dossier uses public source material and existing diagnostic results only. It is not a complete mathematical graph or a verified improvement of ChatGPT."]
(out/"CONTEXT.md").write_text("\n".join(lines)+"\n")
print(json.dumps(summary,ensure_ascii=False))
