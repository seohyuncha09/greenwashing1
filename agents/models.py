from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional

# DESIGN INTENT: We use Pydantic models to force the LLM to return strictly typed, structured JSON.
# This prevents the agent from rambling and ensures the pipeline can deterministically parse the verdicts.

# Extractor Output Models
class EvidenceItem(BaseModel):
    # We force the extractor to cite the specific source document for every fact.
    fact: str = Field(description="The fact, figure, or certification extracted.")
    source_document: str = Field(description="The source document where this fact was found.")
    scope_coverage: str = Field(description="The scope or coverage of the fact (e.g., operational emissions only, 3 of 12 products).")

class EvidenceSummary(BaseModel):
    items: list[EvidenceItem] = Field(description="List of extracted evidence items.")
    # CRITICAL BEHAVIOR: "silent_on" explicitly captures what the documents DO NOT say.
    # This enforces the "Silence is not support" hard rule.
    silent_on: list[str] = Field(description="Topics, metrics, or assertions that the documents do NOT address.")

# Assessor Output Models
class Verdict(str, Enum):
    # Enforcing strict enums prevents the model from making up intermediate verdicts like "MOSTLY SUPPORTED".
    SUPPORTED = "SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY SUPPORTED"
    UNSUBSTANTIATED = "UNSUBSTANTIATED"
    CONTRADICTED = "CONTRADICTED"

class Confidence(str, Enum):
    # "NEEDS_REVIEW" allows the agent to gracefully admit when evidence is too ambiguous, 
    # fulfilling the "Calibrated Confidence" hard rule.
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NEEDS_REVIEW = "needs human review"

class ClaimAssessment(BaseModel):
    claim: str = Field(description="The claim being assessed.")
    verdict: Verdict = Field(description="The verdict of the assessment.")
    confidence: Confidence = Field(description="Confidence level of the verdict.")
    reasoning: str = Field(description="1-3 sentences citing what in the evidence drove the verdict.")
    # Caveat forces the model to flag misleading scope (e.g., "carbon neutral" but only for operations),
    # fulfilling the "Flag Misleading Scope" rule.
    caveat: Optional[str] = Field(None, description="Any scope/wording issue that could mislead, if applicable. Can be empty.")
    relied_on: list[str] = Field(description="Which evidence items the verdict used.")

# Reviewer Output Models
class ReviewAction(str, Enum):
    AGREE = "AGREE"
    REVISE = "REVISE"

class ReviewResult(BaseModel):
    action: ReviewAction = Field(description="Whether to AGREE with the verdict or REVISE it.")
    revision_reason: Optional[str] = Field(None, description="If REVISE, state exactly what is wrong.")
    corrected_verdict: Optional[Verdict] = Field(None, description="If REVISE, the corrected verdict.")
    corrected_confidence: Optional[Confidence] = Field(None, description="If REVISE, the corrected confidence.")
