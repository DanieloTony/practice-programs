# GenAR AI Engineering Challenge — Regulatory Safety Report Generator

An evidence-first AI system designed for automated, audit-ready regulatory safety reporting (PADER, PSUR, DSUR) for pharmaceutical products.

---

## 1. How Do I Run It?

### Prerequisites
- Python 3.10+

### Setup & Dependencies Installation
Install all required dependencies using `requirements.txt`:
```bash
pip install -r requirements.txt
```

### Execution (One Command)
Run the full end-to-end pipeline (Data Ingestion → Analytics → Evidence Extraction → LLM Generation → Grounding Verification → Human Review Check → Evaluation → Exporter):

```bash
python run_pipeline.py
```

To run unit tests:
```bash
python -m unittest discover -s tests -p "test_*.py"
```

### Output Files Generated
Executing `python run_pipeline.py` creates:
- `report_output.md` (Main deliverable in root)
- `output/report_output.md` (Markdown format)
- `output/report_output.html` (Styled HTML format)
- `output/report_output.docx` (Microsoft Word format)
- `output/analytics_summary.json` (Master deterministic analytics JSON)
- `output/evaluation_report.json` (Automated evaluation metrics)
- `prompts/` (Exported prompt templates and `prompts_manifest.json`)

---

## 2. Architecture & Data Flow

The system employs a decoupled, evidence-centric pipeline designed around the rule: **"The report can only say what the data supports."**

```
Raw Safety Data (.xlsx/.csv)
       │
       ▼
[ ICSRDataProcessor ] (Deterministic deduplication & statistical aggregation)
       │
       ▼
[ EvidencePacketBuilder ] (Generates scoped JSON fact packets per section)
       │
       ▼
[ ReportConfig & PromptManager ] (Assembles section prompts & system rules)
       │
       ▼
[ LLM Client / Smart Offline Engine ] (Generates section narrative)
       │
       ▼
[ GroundingVerifier & Evaluator ] (Audits numerical facts & scores grounding)
       │
       ▼
[ HumanReviewWorkflow ] (Approve, flag, edit, or regenerate)
       │
       ▼
[ ReportExporter ] (Markdown, HTML, DOCX)
```

For full diagram and component specifications, see [`architecture.md`](architecture.md).

---

## 3. AI vs. Deterministic Code Split & Rationale

| Operation / Task | Handler | Rationale |
| :--- | :--- | :--- |
| **Deduplication** | **Deterministic Python** | Cases have multiple reaction rows (`1,068` rows vs `1,024` unique `safetyreportid`). Counting unique cases requires exact relational logic, not LLM estimation. |
| **Counts & Rates** | **Deterministic Python** | Seriousness breakdown, age buckets, country percentages, and monthly receipt volumes are computed with 100% exactness in pandas. |
| **PT Frequency Analysis** | **Deterministic Python** | MedDRA Preferred Term counts are extracted deterministically across case and reaction levels. |
| **Evidence Packet Isolation** | **Deterministic Python** | Prevents context pollution. Each section prompt receives ONLY its necessary data slice. |
| **Narrative Synthesis** | **AI (LLM)** | Turns structured evidence packets into professional, regulatory-compliant narrative prose and structured Markdown tables. |
| **Regulatory Formatting** | **AI / Prompts** | Adapts narrative tone to standard 21 CFR 314.80 pharmacovigilance conventions. |
| **Grounding Audit** | **Deterministic Python** | Re-extracts numbers from generated text and verifies them against master evidence facts. |

**Why this split?**
Handing an LLM 1,000+ CSV rows and asking it to write a report leads to hallucinated counts, arithmetic errors, and non-deterministic variations across runs. In regulatory pharmacovigilance, arithmetic errors can cause regulatory non-compliance. Python computes the truth; the LLM articulates it.

---

## 4. Context & Prompt Design

Prompts are section-scoped and modularized under `prompts/`. Each section template enforces four core compliance rules:
1. **Grounding Rule:** State ONLY facts present in the evidence packet.
2. **Neutral Tone:** Professional pharmacovigilance phrasing.
3. **Fact vs. Interpretation:** Distinguish observed numbers from analytical observations. Never declare unverified safety signals.
4. **No Invention:** If data is missing (e.g. actions taken), explicitly state no data was provided.

### Example Prompt Packet (Narrative Summary Section)
```markdown
System Prompt:
You are an expert Regulatory Pharmacovigilance Writer assistant.
Your task is to draft structured, objective, evidence-based sections for safety reports.

User Prompt Template (narrative_summary_prompt):
Draft Section "2. Narrative Summary and Analysis" using the evidence packet below.

EVIDENCE PACKET:
{
  "reporting_period": {
    "start_date": "2024-12-27",
    "end_date": "2025-12-26",
    "duration": "1 Year Reporting Interval"
  },
  "total_cases": 1024,
  "serious_cases": 1023,
  "serious_percentage": 99.9,
  "non_serious_cases": 1,
  "expedited_15_day_alert_cases": 1023,
  "top_3_reactions": ["Acute kidney injury", "Drug ineffective", "Hypotension"],
  "most_common_age_group": "Elderly (75+)",
  "peak_month": {"month": "2025-07", "case_count": 109}
}
```

---

## 5. How the System Stays Grounded

Grounding is enforced at three distinct layers:
1. **Context Boundary (Input Layer):** The LLM never sees raw data—only pre-validated JSON evidence packets.
2. **Explicit Negative Constraints (Prompt Layer):** Prompts explicitly forbid inferring medical conclusions or guessing figures.
3. **Automated Grounding Verifier (Output Audit Layer):** The `GroundingVerifier` (`src/evidence.py`) extracts all numerical tokens from the generated text and verifies them against the master analytics truth set. Any unverified figure causes the section to be flagged for human review.

---

## 6. How to Evaluate at Scale (1,000 Generated Reports)

To evaluate thousands of generated reports automatically without manual human inspection, our system implements `ReportEvaluator` (`src/evaluator.py`), which computes:

1. **Numerical Grounding Score ($S_{\text{ground}}$):**
   $$\text{Grounding Score} = 1.0 - \frac{\text{Unverified Numbers Found}}{\text{Total Numbers Found}}$$
2. **Key Metric Accuracy ($S_{\text{metric}}$):** Verifies presence and exactness of critical regulatory metrics (Total cases = 1024, Serious = 1023, Alerts = 1023).
3. **Factual Evidence Coverage ($S_{\text{cov}}$):** Measures percentage of evidence packet facts mentioned in text.
4. **Composite Quality Index:**
   $$\text{Quality Index} = 0.5 \cdot S_{\text{ground}} + 0.3 \cdot S_{\text{metric}} + 0.2 \cdot S_{\text{cov}}$$

Reports scoring $\ge 0.85$ pass regulatory audit automatically; reports below $0.85$ are flagged for human review.

---

## 7. Known Limitations

1. **System Organ Class (SOC) Mapping:** The supplied dataset provided Preferred Terms (PTs) but omitted MedDRA SOC codes. The report correctly analyzes data at the PT level and notes the absence of SOC grouping.
2. **Product Label / Expectedness Data:** Product label / CCDS references were not provided in the dataset. Expectedness (labelled vs unlabelled) is noted as out of scope for Version 0.
3. **History of Actions Data:** No regulatory actions data was provided. The system explicitly states this in Section 7 rather than inventing actions.

---

## 8. Version 1 & Future Reusability (Extending Past PADER)

The architecture was specifically designed so that supporting new report types—such as **PSUR**, **PBRER**, **DSUR**, or **CSR**—requires **zero code changes**, only configuration additions.

### How to Add a New Report Type
1. Define a new `ReportTypeConfig` in `src/config.py`:
```python
PSUR_CONFIG = ReportTypeConfig(
    report_type_id="psur",
    report_title="Periodic Safety Update Report (PSUR / PBRER)",
    regulatory_reference="ICH E2C(R2)",
    sections=[
        ReportSectionConfig("reporting_period", "1. Executive Summary", "reporting_period", "reporting_period_prompt"),
        ReportSectionConfig("summary_analysis_of_cases", "2. Tabulations", "summary_analysis_of_cases", "summary_analysis_prompt"),
        ReportSectionConfig("reaction_analysis", "3. Signal Evaluation", "reaction_analysis", "reaction_analysis_prompt")
    ]
)
```
2. Pass `report_type="psur"` to `run_pipeline.py`.

Because section dependencies, evidence packets, and prompt templates are fully decoupled, any regulatory report format can be generated over the same core data engine.
