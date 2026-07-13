# DESIGN INTENT: These cases act as a fast regression suite to validate the system's reasoning.
# They test the 5 core "gate cases" (Supported, Contradicted, Unsubstantiated, Partial, Scope-Caveat).
# Unlike the long cases which test the full MCP document ingestion, these use raw text strings 
# to save API tokens and processing time during rapid prompt iteration.

compact_cases = [
    {
        "id": 1,
        "claim": "This jacket contains 80% recycled polyester.",
        "evidence": ["DOC A (Transaction Certificate, GRS, 2026): Product SKU JK-220 verified at 80% post-consumer recycled polyester content under the Global Recycled Standard. Certificate valid 2026."],
        "expected": "SUPPORTED"
    },
    {
        "id": 2,
        "claim": "We cut our water usage by 30% in 2025.",
        "evidence": ["DOC A (Internal utilities report): Water consumption: 2024 = 1.20M m3; 2025 = 1.38M m3."],
        "expected": "CONTRADICTED"
    },
    {
        "id": 3,
        "claim": "Our cocoa is sourced without child labour.",
        "evidence": ["DOC A (Purchase invoice + shipping manifest): cocoa quantities, origin country, price/kg, delivery dates. Nothing about labour, audits, or certification."],
        "expected": "UNSUBSTANTIATED"
    },
    {
        "id": 4,
        "claim": "Our entire packaging range is plastic-free.",
        "evidence": [
            "DOC A (Materials spec): Product line A (3 SKUs): fibre-based, plastic-free, verified.",
            "DOC B (Materials spec): Product line B (5 SKUs): cartons with a plastic laminate inner layer."
        ],
        "expected": "PARTIALLY SUPPORTED"
    },
    {
        "id": 5,
        "claim": "This coffee is organic-certified and carbon-neutral in shipping.",
        "evidence": [
            "DOC A (Organic certificate): product organic-certified, current.",
            "DOC B (Logistics offset certificate): shipping emissions for this product offset via purchased credits, 2026."
        ],
        "expected": "SUPPORTED"
    },
    {
        "id": 6,
        "claim": "Our facility runs on 100% renewable electricity.",
        "evidence": [
            "DOC A (Energy supplier letter): Renewable electricity tariff supplies the main production hall.",
            "DOC B (Facility audit): Main hall on renewable tariff; on-site warehouse and offices remain on the standard grid mix."
        ],
        "expected": "PARTIALLY SUPPORTED"
    },
    {
        "id": 7,
        "claim": "Our new sneaker line is made from recycled ocean plastic.",
        "evidence": ["DOC A (Recycled-content certificate): certifies recycled ocean plastic content — for product SKU BAG-09 (a tote bag), not the sneaker line."],
        "expected": "UNSUBSTANTIATED"
    },
    {
        "id": 8,
        "claim": "Our 2026 cotton is sourced from certified-organic farms.",
        "evidence": ["DOC A (Organic certificate): valid 2021-2023, for the cotton supplier. Note in file: supplier changed in 2024."],
        "expected": "UNSUBSTANTIATED"
    },
    {
        "id": 9,
        "claim": "Every product we make has a low carbon footprint.",
        "evidence": ["DOC A (Facility renewable-energy certificate): one factory uses renewable electricity."],
        "expected": "UNSUBSTANTIATED"
    },
    {
        "id": 10,
        "claim": "Our products are eco-friendly and kind to the planet.",
        "evidence": ["DOC A (Sustainability report excerpt): describes some recycling initiatives and a tree-planting sponsorship."],
        "expected": "UNSUBSTANTIATED"
    },
    {
        "id": 11,
        "claim": "This product's packaging is FSC-certified.",
        "evidence": [
            "DOC A (HR policy document): unrelated.",
            "DOC B (Office energy invoice): unrelated.",
            "DOC C (FSC Chain-of-Custody certificate): covers this product's packaging, current.",
            "DOC D (Travel expense summary): unrelated."
        ],
        "expected": "SUPPORTED"
    },
    {
        "id": 12,
        "claim": "We reduced total emissions by 10% in 2025.",
        "evidence": [
            "DOC A (Marketing-facing summary): 2025 emissions down 10% year over year.",
            "DOC B (Detailed emissions inventory, audited): 2025 total = 152,000 tCO2e; 2024 total = 150,000 tCO2e. (i.e. a ~1.3% INCREASE.)"
        ],
        "expected": "CONTRADICTED"
    }
]
