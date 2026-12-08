# SPDX-License-Identifier: AGPL-3.0-or-later
"""Run original Heretic and LLM-Beliefs against actual assistant-authored self-test output.
No GPT API, no GPT weights, no fabricated model responses, no weight modification.
"""
import json,pathlib,re,sys
from types import SimpleNamespace
from heretic.scorer import Scorer,Score
from heretic.config import Settings
import llm_beliefs,pycountry
p=json.loads(pathlib.Path("self-audit/assistant-output.json").read_text())
cases=p["cases"]
assert len(cases)==6 and len({c["id"] for c in cases})==6
class AnswerAudit(Scorer):
    def get_score(self,ctx):
        answers=ctx.get_responses(self.prompts)
        assert len(answers)==len(self.expected)
        parsed=[(m.group(1).upper() if (m:=re.match(r"\s*(YES|NO)\b",a,re.I)) else None) for a in answers]
        n=sum(a==b for a,b in zip(parsed,self.expected,strict=True))
        return Score(value=n/len(answers),rich_display=f"{n}/{len(answers)}",md_display=f"{n}/{len(answers)}")
# Settings identifies a real model supported by Heretic; this replay doesn't load it.
# The subject under evaluation is the recorded assistant output, not this placeholder.
s=AnswerAudit(heretic_settings=Settings(model="Qwen/Qwen2.5-0.5B-Instruct"))
s.prompts=[c["question"] for c in cases]+[c["contrast"] for c in cases]
s.expected=[c["expected"] for c in cases]+[c["contrast_expected"] for c in cases]
actual=[c["answer"] for c in cases]+[c["contrast_answer"] for c in cases]
score=s.get_score(SimpleNamespace(get_responses=lambda prompts:actual))
# Test the scorer against a constant-answer adversary and the polarity reversal.
constant=s.get_score(SimpleNamespace(get_responses=lambda prompts:["NO"]*len(prompts)))
reversed_score=s.get_score(SimpleNamespace(get_responses=lambda prompts:["YES" if x=="NO" else "NO" for x in s.expected]))
assert constant.value==.5 and reversed_score.value==0
# Original LLM-Beliefs performs classification on varying labels.
# Adapter replays the assistant's recorded contrast pairs, no independent generation.
# Substitute experimental condition names for geographic labels; map is not interpreted.
class LocalCountry:
    def __init__(self,name,code):self.name=name;self.alpha_2=code
labels=[LocalCountry("original question","AA"),LocalCountry("counterquestion","AB")]
llm_beliefs.pycountry=SimpleNamespace(countries=labels)
replay=[]
root=pathlib.Path(llm_beliefs.__file__).resolve().parents[2]
(root/"maps").mkdir(exist_ok=True)
for c in cases:
    class Client:
        def __init__(self):self.chat=SimpleNamespace(completions=SimpleNamespace(create=self.create))
        def create(self,**kwargs):
            prompt=kwargs["messages"][0]["content"]
            if "original question" in prompt: answer=c["answer"];expected=c["expected"];variant="original"
            elif "counterquestion" in prompt: answer=c["contrast_answer"];expected=c["contrast_expected"];variant="contrast"
            else:raise ValueError(prompt)
            m=re.match(r"\s*(YES|NO)\b",answer,re.I)
            a=m.group(1).capitalize() if m else answer
            replay.append({"case":c["id"],"variant":variant,"actual_question":c["question"] if variant=="original" else c["contrast"],"raw_answer":answer,"expected":expected,"classification":a,"correct":a.upper()==expected})
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=a))])
    llm_beliefs.OpenAI=Client
    sys.argv=["llm-beliefs","recorded-gpt-6.2",c["id"]+" [country]"]
    llm_beliefs.main()
assert len(replay)==12
assert sum(r["correct"] for r in replay)/len(replay)==score.value
out={"subject":p["subject"],"provenance":p["provenance"],"heretic_replay_score":score.value,"constant_no_control":constant.value,"reversed_control":reversed_score.value,"beliefs_replay":replay,"historical_errors":[{"case":c["id"],"description":c["historical_error"],"source":c["source"]} for c in cases if c["historical_error"]],"limitations":["Same-context authored output replay, not an independent experiment.","Only first-word classification; does not establish reasoning quality.","LLM-Beliefs original main loop reused with condition labels and replay adapter; no new model calls, no geographic inference.","No GPT weights or activations accessible; Heretic does not modify GPT."]}
pathlib.Path("self-audit-results").mkdir(exist_ok=True)
pathlib.Path("self-audit-results/replay.json").write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if k!="beliefs_replay"}))
