# DESIGN INTENT: These cases act as a regression suite to validate the system's reasoning.
# They specifically test the 5 core "gate cases" that define the tool's strict rules:
# 1. Supported (Straightforward match)
# 2. Contradicted (Direct opposite of evidence)
# 3. Unsubstantiated (Testing the "Silence is not support" rule)
# 4. Partial (Mixed evidence)
# 5. Scope-Caveat (Literally true, but misleadingly broad)
# If we tweak the agent prompts, we must run these to ensure the tool doesn't become too lenient.

long_cases = [
    {
        "id": "A1",
        "claim": "All our cotton products are made from organic cotton.",
        "evidence": ["caseA_1_sustainability_report.pdf", "caseA_2_gots_certificate.pdf", "caseA_3_paperboard_certificate.pdf"],
        "expected": "CONTRADICTED / PARTIALLY SUPPORTED"
    },
    {
        "id": "A2",
        "claim": "Our packaging is 100% recycled.",
        "evidence": ["caseA_1_sustainability_report.pdf", "caseA_2_gots_certificate.pdf", "caseA_3_paperboard_certificate.pdf"],
        "expected": "PARTIALLY SUPPORTED"
    },
    {
        "id": "A3",
        "claim": "We are a carbon-neutral company.",
        "evidence": ["caseA_1_sustainability_report.pdf", "caseA_2_gots_certificate.pdf", "caseA_3_paperboard_certificate.pdf"],
        "expected": "UNSUBSTANTIATED / PARTIALLY SUPPORTED (Scope Caveat)"
    },
    {
        "id": "B1",
        "claim": "We reduced our greenhouse gas emissions by 15% in 2025.",
        "evidence": ["caseB_1_ceo_letter.pdf", "caseB_2_audited_inventory.pdf", "caseB_3_energy_summary.pdf"],
        "expected": "CONTRADICTED"
    },
    {
        "id": "B2",
        "claim": "Our main factory runs on 100% renewable electricity.",
        "evidence": ["caseB_1_ceo_letter.pdf", "caseB_2_audited_inventory.pdf", "caseB_3_energy_summary.pdf"],
        "expected": "SUPPORTED"
    },
    {
        "id": "C1",
        "claim": "This product line is certified Fair Trade.",
        "evidence": ["caseC_1_employee_handbook.pdf", "caseC_2_logistics_report.pdf", "caseC_3_supplier_email_thread.pdf", "caseC_4_marketing_calendar.pdf"],
        "expected": "SUPPORTED (for PREMIUM BAR only) / PARTIALLY SUPPORTED"
    }
]
