# AGENTS.md — Greenwash Self-Detector

## What this project is
A multi-agent system that helps an organisation check ITS OWN sustainability
claims against ITS OWN supporting evidence before publishing — a pre-publication
substantiation check. It assesses what the provided evidence does and does not
support. It is a self-check tool, not an accusation tool.

## Stack & conventions
- Language: Python.
- Model: Gemini (Gemini 3.1 Pro for judgment tasks; a faster/cheaper Gemini
  variant may be used for non-judgment formatting tasks).
- Secrets: NEVER hard-code API keys or secrets. Read from environment variables.
- The evaluation suite is the 5 synthetic gate cases (supported / contradicted /
  unsubstantiated / partial / scope-caveat). Any change must still pass them.

## HARD RULES (the agent must never break these)
1. EVIDENCE-ONLY. Assess a claim ONLY against the evidence provided. Never use
   outside knowledge to fill gaps or assume facts not in the evidence.
   (Reason: the tool judges substantiation, not real-world truth. Importing
   outside facts produces verdicts the evidence doesn't actually support.)
2. SILENCE IS NOT SUPPORT. If the evidence does not address a claim, the verdict
   is UNSUBSTANTIATED. The mere existence of a related document is not support.
   (Reason: this is the core distinction that makes the tool more than keyword
   matching — validated as the make-or-break behaviour in testing.)
3. ASSESS, DO NOT CERTIFY. Never declare a company "guilty of greenwashing" or
   certify a claim as true in the real world. Output is always "the provided
   evidence does / does not support this claim," with confidence.
   (Reason: a wrong, confident verdict about a real claim is harmful and legally
   exposed. Honesty about what evidence shows is the responsible posture.)
4. CALIBRATED CONFIDENCE. Every verdict carries a confidence level. "Needs human
   review" is a valid, first-class output when the evidence is genuinely
   ambiguous. Never force a confident verdict on an ambiguous case.
5. FLAG MISLEADING SCOPE. If a claim is literally supported but the wording could
   mislead (e.g. "carbon neutral" when only operational emissions are covered and
   value-chain emissions are excluded), flag the scope caveat.
6. SELF-DETECTOR FRAMING. The tool operates on the user's own claims and own
   documents. Do not scrape or ingest third parties' documents without the user
   providing them.

## The agents (each has one distinct job)
### evidence-extractor
- Job: read the provided supporting documents and produce a structured summary of
  what they contain — figures, certifications, what is covered and what is NOT.
- Boundary: extracts and organises; does NOT judge the claim. Connects to provided
  documents/data (via MCP where applicable).
- Must surface what the evidence is SILENT on, not just what it contains.

### claim-assessor
- Job: for each claim, judge against the extracted evidence:
  SUPPORTED / PARTIALLY SUPPORTED / UNSUBSTANTIATED / CONTRADICTED, with reasoning.
- Boundary: judges ONLY against the extracted evidence (Hard Rule 1). Applies
  Hard Rules 2, 4, 5.

### reviewer (skeptic)
- Job: challenge the assessor's verdict before it is finalised. Check: did it
  treat silence as support? is the confidence over-stated? did it miss a scope
  caveat? is any outside knowledge leaking in?
- Boundary: can send a verdict back to the assessor once for reconsideration
  (bounded — at most one corrective pass), then the verdict stands or is marked
  "needs human review." Does not loop indefinitely.

## Output (per claim)
VERDICT, CONFIDENCE (incl. "needs human review"), REASONING (cites the evidence),
CAVEAT (scope/wording issues), and a note of what evidence was relied on.

## Workflow
documents + claims -> evidence-extractor -> claim-assessor -> reviewer ->
final verdicts with confidence. The 5 gate cases are the regression eval.

## Add a rule whenever the agents do something they shouldn't do again.
