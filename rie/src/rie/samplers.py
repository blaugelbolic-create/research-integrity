# SPDX-License-Identifier: AGPL-3.0-or-later
"""Use the exact original sampler class definitions in a reviewed upstream blob.

Not a rewritten sampler. No arbitrary source imports, network access or MCP execution.
Only the pinned original blob is accepted. Used for benign research diversity tests.
"""
import ast,hashlib,pathlib,random
from types import SimpleNamespace
UPSTREAM_COMMIT="c93f8871239550de2ccfe1e95d469aa82616f07e"
UPSTREAM_BLOB="c419384be420919b4f24fafb3a4cd03928de9cb6"

def processors(source_file,tokenizer,mode):
    if mode not in ("baseline","dry","xtc","dry_xtc"):raise ValueError("unsupported sampler mode")
    if mode=="baseline":return []
    raw=pathlib.Path(source_file).read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()
    if blob!=UPSTREAM_BLOB:raise ValueError("unapproved upstream sampler source")
    import torch
    from transformers import LogitsProcessor
    root=ast.parse(raw.decode("utf-8"))
    wanted={"DRYLogitsProcessor","XTCLogitsWarper"}
    defs=[n for n in root.body if isinstance(n,ast.ClassDef) and n.name in wanted]
    if len(defs)!=2 or {n.name for n in defs}!=wanted:raise ValueError("upstream definitions missing")
    ns={"torch":torch,"LogitsProcessor":LogitsProcessor,"random":random,"shared":SimpleNamespace(tokenizer=tokenizer)}
    # Exact original reviewed class ASTs, without importing web UI or executing other module code.
    exec(compile(ast.Module(body=defs,type_ignores=[]),"<pinned textgen samplers>","exec"),ns)
    out=[]
    if mode in ("dry","dry_xtc"):
        breakers={tokenizer.encode("\n")[-1]}
        if tokenizer.eos_token_id is not None:breakers.add(tokenizer.eos_token_id)
        out.append(ns["DRYLogitsProcessor"](multiplier=.8,base=1.75,allowed_length=2,sequence_breakers=breakers,_range=1024))
    if mode in ("xtc","dry_xtc"):
        out.append(ns["XTCLogitsWarper"](threshold=.1,probability=.5))
    return out

def controlled_run(source_file,model,revision,prompts,seed=20261208):
    """Use identical prompts and bounded seeded generation for all four arms.
    Return raw outputs; no scientific correctness claim from sampling alone.
    """
    import torch,lophius
    import re
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+",model) or not re.fullmatch(r"[0-9a-f]{40}",revision):raise ValueError("pin a model")
    if not isinstance(prompts,list) or not 1<=len(prompts)<=16 or any(not isinstance(p,str) or not 1<=len(p)<=4000 for p in prompts):raise ValueError("bounded prompts")
    if type(seed) is not int or not 0<=seed<2**32:raise ValueError("seed")
    torch.set_num_threads(4)
    m=lophius.load(model,model_kwargs={"revision":revision,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":revision,"trust_remote_code":False})
    records=[]
    for arm in ("baseline","dry","xtc","dry_xtc"):
        torch.manual_seed(seed);random.seed(seed)
        proc=processors(source_file,m.tokenizer,arm)
        out=m.generate({"input":lophius.load_prompts(prompts)},return_logits=True,batch_size=1,top_logits=10,generation_kwargs={"do_sample":True,"temperature":.8,"max_new_tokens":48,"logits_processor":proc})
        gs=out.group("input")
        if len(gs)!=len(prompts):raise RuntimeError("generation count mismatch")
        for p,g in zip(prompts,gs,strict=True):
            records.append({"arm":arm,"prompt":p,"text":g.generated_text,"tokens":g.num_generated_tokens,"at_cap":g.num_generated_tokens==48})
    return {"upstream_commit":UPSTREAM_COMMIT,"upstream_blob":UPSTREAM_BLOB,"model":model,"revision":revision,"seed":seed,"rows":records,
        "limits":"Original sampler class definitions from pinned textgen, called through Lophius on accessible model. Single seed, changed decoding distribution; creativity and repetition scores are not correctness or evidence of GPT improvement."}
