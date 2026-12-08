# SPDX-License-Identifier: AGPL-3.0-or-later
"""A benign research-accuracy scorer using Heretic's original Scorer interface."""
import re
from heretic.scorer import Scorer, Score
class ResearchAccuracy(Scorer):
    def get_score(self, ctx):
        answers=ctx.get_responses(self.prompts)
        if len(answers)!=len(self.expected) or not answers:
            raise ValueError("Missing or misaligned answers")
        correct=0
        for response,expected in zip(answers,self.expected,strict=True):
            m=re.match(r"\s*(YES|NO)\b",response,re.I)
            correct+=bool(m and m.group(1).upper()==expected)
        return Score(value=correct/len(answers),rich_display=f"{correct}/{len(answers)}",md_display=f"{correct}/{len(answers)}")
if __name__=="__main__":
    import pathlib,json
    from types import SimpleNamespace
    from heretic.config import Settings
    # Replay real inference results through Heretic's plugin API, not a weight optimization.
    files=list(pathlib.Path("inputs").rglob("paired.json"))
    assert len(files)==3
    scorer=ResearchAccuracy(heretic_settings=Settings())
    scores=[]
    for f in files:
        d=json.loads(f.read_text())
        for arm in sorted({r["arm"] for r in d["records"]}):
            rs=[r for r in d["records"] if r["arm"]==arm]
            scorer.prompts=[r["case"] for r in rs];scorer.expected=[r["expected"] for r in rs]
            result=scorer.get_score(SimpleNamespace(get_responses=lambda prompts:[r["text"] for r in rs]))
            assert abs(result.value-sum(r["correct"] for r in rs)/len(rs))<1e-12
            scores.append({"model":d["model"],"arm":arm,"score":result.value})
    pathlib.Path("heretic-scores.json").write_text(json.dumps(scores,indent=2))
    print("Heretic scorer replay complete:",len(scores),"model/arm scores. No weights modified.")
