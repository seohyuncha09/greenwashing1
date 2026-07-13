import os
import json
import httpx
from dotenv import load_dotenv
from google import genai

# Disable SSL verification for local workspace execution via monkeypatch
original_init = httpx.Client.__init__
def new_init(self, *args, **kwargs):
    kwargs['verify'] = False
    original_init(self, *args, **kwargs)
httpx.Client.__init__ = new_init

from agents.evidence_extractor.agent import EvidenceExtractor
from agents.claim_assessor.agent import ClaimAssessor
from agents.reviewer.agent import Reviewer
from agents.models import ReviewAction

def run_with_retries(func, *args, **kwargs):
    import time
    import sys
    max_retries = 5
    for attempt in range(max_retries):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            if "quota" in str(e).lower() or "429" in str(e):
                print(f"\\n[FATAL] Rate-limit or quota error encountered: {e}")
                print("Stopping run immediately as requested to preserve quota.")
                sys.exit(1)
            print(f"    [API Error: {e}] Retrying in 20s... (Attempt {attempt+1}/{max_retries})")
            time.sleep(20)
    raise Exception("Max retries exceeded.")

def run_custom_claim(claim: str, evidence_files: list) -> dict:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise Exception("API Key not found.")
    client = genai.Client(api_key=api_key)
    extractor = EvidenceExtractor(client)
    assessor = ClaimAssessor(client)
    reviewer = Reviewer(client)

    import asyncio
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from document_parser import parse_document

    async def fetch_docs(items):
        parsed_texts = []
        server_params = StdioServerParameters(command="python", args=["mcp_server.py"])
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                for item in items:
                    if item.endswith(".pdf") or item.endswith(".txt") or item.endswith(".csv"):
                        try:
                            res = await session.call_tool("read_document", arguments={"filename": item})
                            b64 = res.content[0].text
                            text = parse_document(b64, item)
                            parsed_texts.append(f"--- Document: {item} ---\n{text}")
                        except Exception as e:
                            parsed_texts.append(f"[Error fetching {item}]")
                    else:
                        parsed_texts.append(item)
        return parsed_texts

    evidence_doc = asyncio.run(fetch_docs(evidence_files))
    
    # We run without the sys.exit retries so errors bubble up to Flask
    evidence_summary = extractor.run(evidence_doc)
    assessment = assessor.run(claim, evidence_summary)
    review_result = reviewer.run(claim, assessment, evidence_summary)

    if review_result.action == ReviewAction.REVISE:
        assessment = assessor.run(claim, evidence_summary, previous_feedback=review_result.revision_reason)

    return {
        "case_id": "CUSTOM",
        "expected": "N/A (Live User Claim)",
        "assessment": assessment.model_dump(),
        "reviewer_action": review_result.action.value
    }

def main():
    load_dotenv()
    print("Greenwash Self-Detector starting...")
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_gemini_api_key_here":
        print("Please set your GEMINI_API_KEY in the .env file.")
        return

    client = genai.Client(api_key=api_key)
    
    extractor = EvidenceExtractor(client)
    assessor = ClaimAssessor(client)
    reviewer = Reviewer(client)

    import sys
    from test_cases_compact import compact_cases
    from test_cases_long import long_cases
    
    suite_type = sys.argv[1] if len(sys.argv) > 1 else "compact"
    
    if suite_type == "mcp-test":
        import asyncio
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        from document_parser import parse_document

        async def run_mcp_test():
            server_params = StdioServerParameters(command="python", args=["mcp_server.py"])
            print("--- STARTING MCP TEST PIPELINE ---")
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    
                    print("Requesting document list from MCP server...")
                    result = await session.call_tool("list_documents", arguments={})
                    import ast
                    try:
                        docs_list = ast.literal_eval(result.content[0].text)
                    except:
                        docs_list = [
                            "caseA_1_sustainability_report.pdf", "caseA_2_gots_certificate.pdf", "caseA_3_paperboard_certificate.pdf",
                            "caseB_1_ceo_letter.pdf", "caseB_2_audited_inventory.pdf", "caseB_3_energy_summary.pdf",
                            "caseC_1_employee_handbook.pdf", "caseC_2_logistics_report.pdf", "caseC_3_supplier_email_thread.pdf", "caseC_4_marketing_calendar.pdf"
                        ]
                    print(f"Documents found: {docs_list}")
                    
                    for filename in docs_list:
                        print(f"\\nFetching '{filename}'...")
                        try:
                            file_res = await session.call_tool("read_document", arguments={"filename": filename})
                            file_b64 = file_res.content[0].text
                            print(f"Fetched {filename}. Parsing...")
                            text = parse_document(file_b64, filename)
                            print(f"--- EXTRACTED TEXT FROM {filename} ---\\n{text}\\n" + "-"*40)
                        except Exception as e:
                            print(f"Error processing {filename}: {e}")

        asyncio.run(run_mcp_test())
        return

    if suite_type == "long":
        test_cases = long_cases
        output_file = "results_long.jsonl"
    else:
        test_cases = compact_cases
        output_file = "results_compact.jsonl"

    case_prefix = sys.argv[2] if len(sys.argv) > 2 else None
    if case_prefix:
        test_cases = [c for c in test_cases if str(c['id']).startswith(case_prefix)]
        print(f"Filtering cases to prefix '{case_prefix}': {len(test_cases)} cases matched.")

    num_cases = len(test_cases)
    calls_per_case = 4 # Extractor, Assessor, Reviewer, and potential Revision
    total_calls = num_cases * calls_per_case
    pause_time = 15

    print("\\n" + "="*50)
    print(f"RUN RESOURCE PROFILE: {suite_type.upper()} SUITE")
    print("="*50)
    print(f"Extractor Agent : Model='gemini-2.5-flash', Temp=Default")
    print(f"Judgment Agents : Model='gemini-2.5-flash', Assessor Temp=0.2, Reviewer Temp=0.1")
    print(f"API calls/case  : Up to {calls_per_case} (Extractor, Assessor, Reviewer, Assessor Revision)")
    print(f"Total test cases: {num_cases}")
    print(f"Max total calls : {total_calls} API requests")
    print(f"Configured pause: {pause_time}s (time.sleep) between calls")
    print("\\n* NOTE on Free-Tier Quota:")
    print("  Documented limits: ~15 Requests Per Minute (RPM) and ~1500 Requests Per Day (RPD) for gemini-2.5-flash.")
    print("  (Please verify against your actual Google account, as live quota may differ.)")
    print(f"  This run = up to {total_calls} calls over ~{total_calls * pause_time / 60:.1f} minutes.")
    print("  If your daily limit is 20 requests (as seen in some free-tier accounts), you WILL hit the wall.")
    print("="*50 + "\\n")

    final_results = []

    for idx, case in enumerate(test_cases):
        print(f"\\n{'='*50}\\nCASE {case['id']}\\n{'='*50}")
        claim = case['claim']
        evidence_doc = case['evidence'] # Note: this is now a list
        
        print("--- PRE-PROCESSING: FETCHING EVIDENCE VIA MCP ---")
        import asyncio
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        from document_parser import parse_document
        
        async def fetch_docs(items):
            parsed_texts = []
            server_params = StdioServerParameters(command="python", args=["mcp_server.py"])
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    for item in items:
                        if item.endswith(".pdf") or item.endswith(".txt") or item.endswith(".csv"):
                            try:
                                print(f"  -> Fetching {item} via MCP...")
                                res = await session.call_tool("read_document", arguments={"filename": item})
                                b64 = res.content[0].text
                                text = parse_document(b64, item)
                                parsed_texts.append(f"--- Document: {item} ---\\n{text}")
                            except Exception as e:
                                print(f"  [!] Error fetching {item}: {e}")
                                parsed_texts.append(f"[Error fetching {item}]")
                        else:
                            # It's raw text (e.g., from compact cases)
                            parsed_texts.append(item)
            return parsed_texts
            
        # Replace the evidence array with the fully fetched and parsed texts
        evidence_doc = asyncio.run(fetch_docs(evidence_doc))
        
        # DESIGN INTENT (PIPELINE): The linear flow enforces separation of concerns.
        # 1. Extractor synthesizes raw documents into facts (no judgment).
        print("\n--- STEP 1: EXTRACTING EVIDENCE ---")
        evidence_summary = run_with_retries(extractor.run, evidence_doc)
        print(f"Extraction complete. Found {len(evidence_summary.items)} items.")
        print(f"Silent on: {evidence_summary.silent_on}")
        import time
        time.sleep(15)
        
        # 2. Assessor makes the initial judgment based ONLY on the summary.
        print(f"\n--- STEP 2 & 3: ASSESSING AND REVIEWING CLAIM ---")
        print(f"> Processing claim: '{claim}'")
        
        # Initial Assessment
        assessment = run_with_retries(assessor.run, claim, evidence_summary)
        time.sleep(15)
        
        # 3. Reviewer acts as the internal skeptic, auditing the Assessor's logic.
        review_result = run_with_retries(reviewer.run, claim, assessment, evidence_summary)
        time.sleep(15)
        
        # 4. Corrective Pass. 
        # CRITICAL BEHAVIOR: This loop is bounded to exactly ONE revision pass. 
        # Infinite debate loops between LLMs are a common failure mode; bounded loops guarantee completion.
        if review_result.action == ReviewAction.REVISE:
            print(f"  [!] Reviewer challenged the verdict! Reason: {review_result.revision_reason}")
            # Corrective Pass
            assessment = run_with_retries(assessor.run, claim, evidence_summary, previous_feedback=review_result.revision_reason)
            time.sleep(15)
        else:
            print("  [+] Reviewer agreed with the verdict.")
            
        case_result = {
            "case_id": case["id"],
            "expected": case.get("expected", ""),
            "assessment": assessment.model_dump(),
            "reviewer_action": review_result.action.value
        }
        final_results.append(case_result)
        
        # Safely append to output file in case of crash
        with open(output_file, "a") as f:
            f.write(json.dumps(case_result) + "\\n")
        
        print(f"  -> Final Verdict: {assessment.verdict.value} (Confidence: {assessment.confidence.value})")
        print(f"  -> Expected: {case.get('expected')}")
        print(f"  -> Reasoning: {assessment.reasoning}")
        if assessment.caveat:
            print(f"  -> Caveat: {assessment.caveat}")

    print("\\n--- FINAL STRUCTURED OUTPUT ---")
    print(json.dumps(final_results, indent=2))

if __name__ == "__main__":
    main()
