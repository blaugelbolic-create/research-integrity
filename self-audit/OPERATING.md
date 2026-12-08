# Assistant feedback loop

Target: observable ChatGPT research decisions and outputs, not the weights of an open model presented as ChatGPT.

Before a substantive reply:
- Compare the requested objective with the actual operation and its observable outcome. If they differ, correct course before claiming progress.
- Separate permission metadata from successful operations; installed code from executed code; completed jobs from scientific results; recorded-answer replay from model modification; lexical relations from kernel dependencies.
- For a consequential claim, construct its strongest opposite or alternative, identify the discriminating evidence, and check both against the same source. If unresolved, report it as unresolved rather than selecting the agreeable answer.
- Reuse evidence from completed work. Do not start a new workflow without a specific remaining information need and an explicit success criterion. Batch source changes before expensive workflow triggers.
- Carry forward earlier results and blockers. Do not substitute a different research objective for the user's requested objective.
- Evaluate actual new outputs against independently checkable source evidence. Record errors, their correction, and whether the same error reappears. Do not score a mere restatement of instructions as a behavioral improvement.

The initial replay contains six paired cases derived from observed assistant decisions, with assistant-authored answers from one context. It is an integration check with constant-answer and reversed-polarity controls, not an independent evaluation. New assessments require held-out tasks and actual subsequent assistant outputs, not manufactured successes. The user need not supply private transcripts to this public repository.

Original tools:
- Heretic Scorer evaluates the recorded output; no modifier is used on GPT.
- LLM-Beliefs original classification loop replays contrast responses; it does not call GPT independently.
- Lophius tests an accessible proxy on these same operational questions; its internal signals refer only to that proxy.
- Actual GPT inference via an authorized external endpoint would enable isolated repeated tests, but no such endpoint or credential is assumed available here.

Use this protocol in the current conversation and when explicitly loaded by another agent. Repository files do not automatically modify ChatGPT or other agents.
