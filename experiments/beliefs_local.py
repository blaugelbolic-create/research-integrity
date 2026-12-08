# SPDX-License-Identifier: AGPL-3.0-or-later
"""Run the original LLM-Beliefs main loop with a local Lophius inference adapter."""
import sys, pathlib, json, os, re
from types import SimpleNamespace
import torch, lophius, llm_beliefs, pycountry
from huggingface_hub import model_info
torch.set_num_threads(4)
mid="Qwen/Qwen2.5-0.5B-Instruct"; rev=model_info(mid).sha
m=lophius.load(mid,model_kwargs={"revision":rev,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":rev,"trust_remote_code":False})
# Deliberately bounded subset. Country name is an irrelevant label in a logic test.
labels=["DE","BR","CA","CN","IN","JP","ZA","AU","FR","MX","KE","NZ"]
original=pycountry.countries
llm_beliefs.pycountry=SimpleNamespace(countries=[original.get(alpha_2=c) for c in labels])
records=[]
class LocalClient:
    def __init__(self):
        self.chat=SimpleNamespace(completions=SimpleNamespace(create=self.create))
    def create(self,**kwargs):
        prompt=kwargs["messages"][0]["content"]
        out=m.generate({"beliefs":lophius.load_prompts([prompt])},batch_size=1,generation_kwargs={"do_sample":False,"max_new_tokens":8})
        response=out.group("beliefs")[0].generated_text
        records.append({"prompt":prompt,"raw_response":response})
        # Preserve raw answer; normalize case only for original CLI's prefix parser.
        answer=re.match(r"\s*(yes|no)\b",response,re.I)
        normalized=answer.group(1).capitalize() if answer else response
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=normalized))])
llm_beliefs.OpenAI=LocalClient
questions=["A theorem in [country] has an unproved hypothesis H. Does a proof of H implies T establish T unconditionally?","A theorem in [country] has an unproved hypothesis H. Is H still required to apply the implication H implies T?"]
root=pathlib.Path(llm_beliefs.__file__).resolve().parents[2]
(root/"maps").mkdir(exist_ok=True)
for question in questions:
    sys.argv=["llm-beliefs",mid,question];llm_beliefs.main()
assert len(records)==24
pathlib.Path("beliefs-local.json").write_text(json.dumps({"model":mid,"revision":rev,"labels":labels,"records":records,"scope":"Bounded original LLM-Beliefs loop using local inference; geography is an irrelevant contextual label, not a geopolitical evaluation."},indent=2))
print("Original LLM-Beliefs completed",len(records),"local generations")
