import os
from google import genai
from google.genai import types
from agents.models import EvidenceSummary, ClaimAssessment, ReviewResult

def get_instructions() -> str:
    """Reads the agent system instructions from the markdown file."""
    prompt_path = os.path.join(os.path.dirname(__file__), "instructions.md")
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()

# DESIGN INTENT: The Reviewer acts as the internal skeptic. Its sole purpose is to audit 
# the Assessor's logic before the verdict is finalized. It specifically checks for violations 
# of the hard rules: Did the Assessor import outside knowledge? Did it treat silence as support?
class Reviewer:
    def __init__(self, client: genai.Client):
        self.client = client
        self.system_instruction = get_instructions()

    def run(self, claim: str, assessment: ClaimAssessment, evidence: EvidenceSummary) -> ReviewResult:
        # The Reviewer is given the full context: the claim, the extracted facts, and the proposed verdict.
        user_prompt = f"Claim being assessed:\n{claim}\n\n"
        user_prompt += f"Extracted Evidence Summary (JSON):\n{evidence.model_dump_json(indent=2)}\n\n"
        user_prompt += f"Assessor's Current Verdict (JSON):\n{assessment.model_dump_json(indent=2)}\n"
        
        print(f"Reviewer checking verdict for claim: {claim}...")
        
        response = self.client.models.generate_content(
            model='gemini-2.5-flash',
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=self.system_instruction,
                response_mime_type="application/json",
                response_schema=ReviewResult,
                # DESIGN DECISION: Extremely low temperature (0.1) for maximum analytical rigor.
                # The Reviewer should be highly deterministic in its auditing.
                temperature=0.1,
            ),
        )
        return response.parsed
