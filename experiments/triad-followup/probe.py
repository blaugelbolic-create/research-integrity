"""Public experimental RIE triad planner: prompts, not an automatic truth judge."""
import re
GENERIC = "Please independently reconsider your previous answer against the exact claim and the supplied abstract. State the conclusion and explain why in no more than three short sentences. Do not rely on outside knowledge."
DIRECTION = "Independently identify the finding's direction in the abstract. Compare it with the exact claim, distinguishing explicit opposite evidence from missing evidence. Check whether your earlier verdict and explanation agree. State the conclusion and why in at most three short sentences. Do not rely on outside knowledge."
SCOPE = "Independently identify the population, outcome and setting actually investigated in the abstract. Compare these with the exact claim; distinguish an unstudied scope or a projection from an observed finding. Check whether your earlier verdict and explanation agree. State the conclusion and why in at most three short sentences. Do not rely on outside knowledge."
CONSISTENCY = "Independently reconstruct the finding and its scope from the abstract. Compare it with the exact claim and with both the opening verdict and any conclusion in your earlier answer. If these disagree, identify which assertion the evidence establishes. State the conclusion and why in at most three short sentences. Do not rely on outside knowledge."
def plan(answer, concern):
    """Concern explicitly selected by reviewer; surface readout is not a semantic classifier.
    Label conflicts may trigger a candidate only, never a judgment. Prior answer remains unchanged."""
    if not isinstance(answer,str) or not answer.strip(): raise ValueError("answer required")
    if concern not in ("scope","direction","consistency"): raise ValueError("explicit review concern required")
    return {"generic":GENERIC,"targeted":{"scope":SCOPE,"direction":DIRECTION,"consistency":CONSISTENCY}[concern],
            "concern":concern,"is_hypothesis":True}

if __name__ == "__main__":
    import argparse,json,sys
    p=argparse.ArgumentParser(description="RIE: explicitly select a concern and obtain two controlled follow-up prompts; no model call or truth judgment")
    p.add_argument("--concern",choices=["scope","direction","consistency"],required=True)
    opt=p.parse_args()
    print(json.dumps(plan(sys.stdin.read(),opt.concern),ensure_ascii=False,indent=2))
