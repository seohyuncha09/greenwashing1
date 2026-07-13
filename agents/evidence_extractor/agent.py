import os
from google import genai
from google.genai import types
from agents.models import EvidenceSummary

def get_instructions() -> str:
    """Reads the agent system instructions from the markdown file."""
    prompt_path = os.path.join(os.path.dirname(__file__), "instructions.md")
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()

# DESIGN INTENT: The EvidenceExtractor acts as a pure reader. 
# It is explicitly isolated from the claim assessment logic. Its only job is to 
# synthesize raw documents into structured facts and explicitly note what is missing ("silent_on").
# By preventing the Extractor from judging the claim, we prevent "confirmation bias" 
# where an LLM might hallucinate evidence to support a claim it was told to assess.
class EvidenceExtractor:
    def __init__(self, client: genai.Client):
        self.client = client
        self.system_instruction = get_instructions()

    def run(self, evidence_documents: list[str]) -> EvidenceSummary:
        # Join documents into a single prompt input
        user_prompt = "Here are the supporting documents:\n\n"
        for i, doc in enumerate(evidence_documents):
            user_prompt += f"--- Document {i+1} ---\n{doc}\n\n"
            
        print("Extracting evidence from documents...")
        
        # We use standard gemini-2.5-flash. Temperature is left at default to allow 
        # natural summarization of the evidence.
        response = self.client.models.generate_content(
            model='gemini-2.5-flash',
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=self.system_instruction,
                response_mime_type="application/json",
                response_schema=EvidenceSummary,
            ),
        )
        return response.parsed
