# Greenwash Self-Detector

A multi-agent system that lets a company check its own sustainability claims
against its own evidence documents before publishing them. It works out whether
the evidence actually backs up each claim, says clearly when it can't confirm
something, and is built to avoid guessing past what the evidence shows.

It assesses; it doesn't accuse. The system never declares real-world guilt. It
only reports whether the evidence provided supports a claim or not.

---

## The problem

Companies make a lot of sustainability claims: "carbon neutral," "100% recycled,"
"ethically sourced." Plenty of them aren't fully backed by evidence. That's
greenwashing, and it's becoming a legal and reputational risk as regulators start
requiring companies to substantiate their environmental claims.

The gap here is simple. Before a company publishes a claim, how does it check
whether its own evidence actually supports it? A sustainability or compliance team
has the claims they want to make and a stack of supporting documents such as
certificates, reports, audits, and supplier emails. What they don't have is a
rigorous, honest check of whether the documents back up the claims.

---

## The solution

The user provides the claims directly and the evidence documents separately. The
system reads the documents, judges each claim against what the evidence actually
says, and returns a verdict with a confidence level and any caveats about scope.

A verdict is one of `SUPPORTED`, `PARTIALLY SUPPORTED`, `UNSUBSTANTIATED`, or
`CONTRADICTED`. Each comes with a confidence level (including "needs human review"
for genuinely ambiguous cases) and, where it matters, a caveat flagging misleading
scope.

The core design idea: the system judges only against the evidence provided and
won't fill gaps with outside assumptions, even reasonable-sounding ones. This is
deliberate. Greenwashing usually works by getting the reader to assume more than
the evidence proves, so a tool meant to catch it has to hold claims to what the
evidence actually says.

---

## Architecture

The system is a three-agent pipeline running inside a rule harness, with documents
brought in through an MCP server.

![Architecture diagram]( greenwash_self_detector_architecture_final.png)

**Document ingestion (MCP).** Evidence documents (PDF and text files) are fetched
and parsed through a Model Context Protocol server. The parser pulls text out of
multi-page PDFs and keeps track of page boundaries. When it hits a document it
can't read, such as a scanned or image-only PDF, it flags the problem instead of
passing empty text down the line.

**Agent 1, the evidence extractor.** It reads the parsed documents and summarises
what they contain and what they're silent on. It doesn't judge any claim. Its job
is to organise the evidence and note the gaps.

**Agent 2, the claim assessor.** It judges each claim against the extracted
evidence and produces a verdict, a confidence level, its reasoning, and any caveat
about scope.

**Agent 3, the reviewer.** A skeptic that pushes back on the assessor's verdict. It
checks for silence being treated as support, outside knowledge slipping in,
overconfidence, and missed scope caveats. It can send a verdict back to the
assessor once for another pass. After that single revision, the verdict either
stands or gets marked "needs human review."

**The harness.** The harness is everything wrapped around the model: the way the
agents are orchestrated, the single-pass review loop, the structured output, and a
set of hard rules. Those hard rules live in `AGENTS.md` and apply to every agent:

- Judge only against the evidence provided. Don't use outside knowledge to fill gaps.
- Silence is not support. If the evidence doesn't address a claim, it's unsubstantiated.
- Assess, don't certify. The output is always about what the evidence supports, never a declaration of real-world guilt.
- Every verdict carries a confidence level.
- No hard-coded API keys.

One thing worth calling out: most of the system's rigor comes from this harness,
not the model. The pipeline runs reliably on a small, cheap model precisely because
the rules limit what the agents are allowed to conclude.

---

## Results

I validated the system end to end on realistic, multi-page, multi-document evidence.
The documents are synthetic, with no real companies, to steer clear of IP and
defamation problems. Three cases give a sense of what it does:

- **Case A, an apparel company.** It correctly contradicted "all our cotton is
  organic" (only some lines are), partially supported "packaging is 100% recycled"
  (only the cartons are), and flagged an over-broad "carbon-neutral company" claim
  as only partially supported, noting that only operational emissions are offset
  rather than the full value chain.
- **Case B, a food company.** It caught that a marketing letter's "15% emissions
  reduction" clashed with the audited inventory's real figure of about 1.5%, a
  contradiction that spanned two separate documents. It also downgraded a "100%
  renewable electricity" claim because the evidence never actually said 100%.
- **Case C, a pile of mostly irrelevant documents.** It found a single relevant Fair
  Trade certification buried in an email thread among unrelated HR, logistics, and
  marketing files, and it caught the scope limit attached to it.

Across these cases, the reviewer pulled its weight. It revised the assessor several
times, and each time it caught a different kind of mistake: an over-broad scope, a
piece of outside knowledge slipping in, and an ingredient certification being read
as a whole-product certification.

**A note on non-determinism.** Because this is an LLM-based system, the reasoning
varies a little from run to run. A nuance the reviewer catches on one run might be
caught by the assessor itself on another. The core conclusion stays stable — the system
consistently supports or refuses a claim the same way — even if the exact label sometimes
shifts on borderline cases. And because the reasoning is always shown, the explanation makes
the verdict clear regardless of which label a given run lands on. The assessor-reviewer pairing
means a nuance gets caught either way. That's the practical payoff of the multi-agent setup.


---

## Course concepts demonstrated

- **Multi-agent system.** Three separate agents with a single-pass review loop.
- **MCP server.** Documents are brought in and parsed through the Model Context Protocol.
- **Security and guardrails.** The `AGENTS.md` harness enforces evidence-only, assess-don't-certify behaviour.
- **Deployability.** The system runs from the repository with the setup below.
- Built with an agentic development workflow (Antigravity).

---

## Setup

You'll need Python 3.10+ and a Gemini API key.

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Add your Gemini API key in a .env file (never committed)
echo "GEMINI_API_KEY=your_key_here" > .env

# 3. Put evidence documents in the documents/ folder (PDF or text)

# 4a. Check document ingestion without using any API quota
python main.py mcp-test

# 4b. Run the assessment pipeline
python main.py long        # the long multi-document cases
python main.py compact     # the compact single-document cases

# 5. Start the web interface
python web.py
# then open the local URL shown in the terminal (e.g. http://127.0.0.1:8080)
```

The web interface has two modes. Cached results loads validated runs and uses no
API quota. Live analysis lets you type a claim, pick an evidence base, and run the
real pipeline.

**On API keys:** the key is read from the `.env` file at runtime and is never
stored in code. Don't commit your `.env`.

---

## Scope and possible extensions

The current version sticks to what a self-check user actually needs, with a few
clear places it could grow:

- **Scanned or photographed documents (OCR).** The system handles digital documents
  and text-based PDFs, which is the normal case for a company checking its own
  records. Scanned or image-only documents would need OCR, and I left that out on
  purpose. OCR errors could corrupt the evidence and undercut the whole point of the
  tool, so the parser flags those documents rather than guessing. A production
  version would add OCR with confidence-flagging on the extracted text, which fits
  the way the rest of the system handles confidence.
- **User document upload.** The interface runs live analysis against the provided
  evidence bases. The architecture already brings documents in through the MCP
  pipeline, so adding user upload is a small step: an uploaded file just gets written
  to the folder the pipeline already reads.
- **Live deployment.** The system runs from the repository as-is. A hosted version
  would expose the cached-results mode publicly (safe, no API cost) and keep live
  runs behind controlled access to protect the API quota.

These are deliberate choices about scope rather than loose ends. Each one keeps the
core of the tool intact while leaving a clear path to production.

---

## Project structure

```
main.py               orchestrator and the three-agent pipeline
mcp_server.py         MCP server exposing the documents/ folder
document_parser.py    text extraction from PDFs and text files
generate_test_docs.py generates the synthetic evidence PDFs
web.py                Flask backend for the web interface
AGENTS.md             the harness's hard rules
requirements.txt      Python dependencies
.gitignore            files git should not track (including .env)
.env.example          template for your API key file
LICENSE               license for the project
greenwash_self_detector_architecture_final.png   architecture diagram
agents/               the three agents (evidence_extractor, claim_assessor,
                      reviewer) plus shared Pydantic models
documents/            evidence documents (PDF / text)
static/, templates/   the web interface (CSS, JS, HTML)
test_cases_*.py       the evaluation cases with known answers
results_*.jsonl       cached validated run outputs (read by the UI)
```


**🧑‍💻 Author**  
Eszter Varga, PhD – Data Scientist, Researcher  
GitHub: @Timensider
