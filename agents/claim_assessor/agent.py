import os
from google import genai
from google.genai import types
from agents.models import EvidenceSummary, ClaimAssessment

def get_instructions() -> str:
    """Reads the agent system instructions from the markdown file."""
    prompt_path = os.path.join(os.path.dirname(__file__), "instructions.md")
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()

# DESIGN INTENT: The ClaimAssessor strictly judges a claim against the pre-extracted evidence.
# It enforces the "Evidence-Only" hard rule. It does not look at the raw documents, 
# preventing it from bringing in outside knowledge.
class ClaimAssessor:
    def __init__(self, client: genai.Client):
        self.client = client
        self.system_instruction = get_instructions()

    def run(self, claim: str, evidence: EvidenceSummary, previous_feedback: str = None) -> ClaimAssessment:
        user_prompt = f"Claim to assess:\n{claim}\n\n"
        user_prompt += f"Extracted Evidence Summary (JSON):\n{evidence.model_dump_json(indent=2)}\n"
        
        # If the Reviewer rejected the first pass, we feed its critique back in.
        # This allows the Assessor to correct logical flaws (e.g., treating silence as support).
        if previous_feedback:
            user_prompt += f"\n\n--- REVIEWER FEEDBACK TO INCORPORATE ---\n{previous_feedback}\n"
            print(f"Assessing claim (Revision pass): {claim}...")
        else:
            print(f"Assessing claim: {claim}...")
            
        response = self.client.models.generate_content(
            model='gemini-2.5-flash',
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=self.system_instruction,
                response_mime_type="application/json",
                response_schema=ClaimAssessment,
                # DESIGN DECISION: Low temperature (0.2) because assessment requires strict, 
                # deterministic logical reasoning against provided facts, not creative writing.
                temperature=0.2, 
            ),
        )
        return response.parsed
