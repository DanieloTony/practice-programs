"""
Prompt Manager & Template Definitions.
Provides section-specific prompts with strict grounding instructions and dynamic context assembly.
"""

import json
from pathlib import Path
from typing import Dict, Any


SYSTEM_PROMPT = """You are an expert Regulatory Pharmacovigilance Writer assistant.
Your task is to draft structured, objective, evidence-based sections for safety reports (PADER / PSUR).

STRICT COMPLIANCE RULES:
1. GROUNDING RULE: You must ONLY state numbers, case counts, percentages, and clinical findings explicitly provided in the SUPPLIED EVIDENCE PACKET. Never invent, extrapolate, or estimate figures.
2. NEUTRAL REGULATORY TONE: Maintain an objective, professional, pharmacovigilance tone.
3. SEPARATION OF FACTS & INTERPRETATION: Clearly distinguish observed numbers from analytical observations. Do NOT make unbacked medical safety claims or declare safety signals confirmed unless explicitly supported.
4. NO MISSING DATA INFERENCE: If data for a topic (e.g. actions taken, CCDS) is absent or stated as none provided, state clearly that no information was supplied rather than inventing details.
"""


PROMPT_TEMPLATES: Dict[str, str] = {
    "reporting_period_prompt": """Draft Section "1. Reporting Period & Header Information" using the evidence packet below.

EVIDENCE PACKET:
{evidence_json}

INSTRUCTIONS:
- State the product name ({product}), application number ({application_number}), report type, and exact reporting period dates.
- Cite applicable regulatory basis ({regulatory_reference}).
- Present header information cleanly in Markdown formatted summary bullet points or a concise metadata table.
""",

    "narrative_summary_prompt": """Draft Section "2. Narrative Summary and Analysis" using the evidence packet below.

EVIDENCE PACKET:
{evidence_json}

INSTRUCTIONS:
- Summarize total ICSR cases received, breakdown of serious vs non-serious cases, and 15-day alert cases.
- Highlight the most frequently reported adverse reactions ({top_3_reactions_str}).
- Mention primary demographic characteristics (e.g. predominant age group: {most_common_age_group}).
- Explicitly state every number exactly as given in the evidence packet.
- Maintain a neutral, non-conclusory regulatory narrative.
""",

    "summary_analysis_prompt": """Draft Section "3. Summary Analysis of Cases" using the evidence packet below.

EVIDENCE PACKET:
{evidence_json}

INSTRUCTIONS:
- Provide structured aggregate narrative and Markdown tables for:
  1) Total Case Volume & Seriousness Breakdown
  2) Seriousness Criteria Distribution (Death, Hospitalization, Life-threatening, etc.)
  3) Demographic Breakdown (Age Groups, Sex Distribution, Top Countries)
- Ensure all numbers in markdown tables match the evidence packet exactly.
""",

    "reaction_analysis_prompt": """Draft Section "4. Reaction / Adverse Event Analysis" using the evidence packet below.

EVIDENCE PACKET:
{evidence_json}

INSTRUCTIONS:
- Present analysis of adverse reactions reported at the MedDRA Preferred Term (PT) level.
- Include Markdown tables for:
  1) Most Frequently Reported Preferred Terms (overall count)
  2) Top Serious Preferred Terms
  3) Summary of Reported Reaction Outcomes
- Note that System Organ Class (SOC) level grouping was not provided in the dataset and report at the Preferred Term level.
""",

    "serious_cases_prompt": """Draft Section "5. Serious Cases / 15-Day Alert Reports" using the evidence packet below.

EVIDENCE PACKET:
{evidence_json}

INSTRUCTIONS:
- Summarize 15-day expedited alert reports.
- Detail fatal vs non-fatal serious alert counts.
- Present a Markdown tabulation comparing fatal vs non-fatal alerts across reporting sources.
- Emphasize that all alert reports meet expedited criteria under regulatory reporting guidelines.
""",

    "trends_prompt": """Draft Section "6. Trends and Important Observations" using the evidence packet below.

EVIDENCE PACKET:
{evidence_json}

INSTRUCTIONS:
- Analyze temporal reporting trends across months in the reporting interval.
- Identify peak reporting month ({peak_month_str}) and lowest month.
- Discuss demographic concentration (e.g. elderly population 75+).
- Formulate observations strictly as descriptive findings (e.g., "Monthly reports peaked in [Month] with X cases") without declaring unverified causal safety signals.
""",

    "history_of_actions_prompt": """Draft Section "7. History of Safety Actions Taken" using the evidence packet below.

EVIDENCE PACKET:
{evidence_json}

INSTRUCTIONS:
- Review the evidence packet regarding safety-related regulatory actions (label changes, study initiations, market withdrawals).
- State clearly and explicitly that no safety-related regulatory action information was provided in the dataset for this reporting interval.
- Do NOT invent or assume any safety actions.
""",

    "case_index_prompt": """Draft Section "8. Case Index / Individual Case Listing" using the evidence packet below.

EVIDENCE PACKET:
{evidence_json}

INSTRUCTIONS:
- Explain that a structured case listing enables tracing aggregate statistics back to individual safety report records.
- Present a formatted Markdown table of sample case records using the supplied sample cases list with columns:
  Case ID | Received Date | Country | Age | Sex | Preferred Term | Seriousness | Outcome
"""
}


class PromptManager:
    """Manages prompt template lookup, dynamic context assembly, and export."""

    def __init__(self, templates: Dict[str, str] = None):
        self.templates = templates or PROMPT_TEMPLATES

    def assemble_prompt(self, template_id: str, evidence: Dict[str, Any]) -> str:
        """Assembles section prompt by injecting evidence packet into template."""
        if template_id not in self.templates:
            raise KeyError(f"Prompt template ID '{template_id}' not found.")

        template_str = self.templates[template_id]
        evidence_json = json.dumps(evidence, indent=2)

        # Extra variables for formatting
        format_kwargs = {
            "evidence_json": evidence_json,
            "product": evidence.get("product", "Bisoprolol"),
            "application_number": evidence.get("application_number", "B-1"),
            "regulatory_reference": evidence.get("regulatory_reference", "21 CFR 314.80"),
            "top_3_reactions_str": ", ".join(evidence.get("top_3_reactions", [])) if "top_3_reactions" in evidence else "",
            "most_common_age_group": str(evidence.get("most_common_age_group", "")),
            "peak_month_str": str(evidence.get("peak_month", {}).get("month", "")) if "peak_month" in evidence else ""
        }

        return template_str.format(**format_kwargs)

    def export_prompts_to_disk(self, output_dir: str = "prompts") -> None:
        """Exports prompt templates to disk as JSON/MD files for transparency."""
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)

        for template_id, content in self.templates.items():
            file_path = out_path / f"{template_id}.md"
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(f"# Prompt Template: {template_id}\n\n{content}")

        manifest_path = out_path / "prompts_manifest.json"
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump({
                "system_prompt": SYSTEM_PROMPT,
                "templates": self.templates
            }, f, indent=2)
