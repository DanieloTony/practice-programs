"""
Report Type Configuration Framework.
Decouples report sections, required evidence packets, and prompt templates.
Allows adding new report types (e.g. PSUR, DSUR, PBRER) purely through configuration.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any


@dataclass
class ReportSectionConfig:
    """Config definition for an individual section within a safety report."""
    section_id: str
    title: str
    evidence_key: str
    prompt_template_id: str
    is_llm_generated: bool = True
    output_format: str = "markdown"


@dataclass
class ReportTypeConfig:
    """Config definition for a full report type (e.g., PADER, PSUR, DSUR)."""
    report_type_id: str
    report_title: str
    regulatory_reference: str
    sections: List[ReportSectionConfig] = field(default_factory=list)


# Standard PADER Report Configuration (21 CFR 314.80)
PADER_CONFIG = ReportTypeConfig(
    report_type_id="pader",
    report_title="Periodic Adverse Drug Experience Report (PADER)",
    regulatory_reference="21 CFR 314.80(c)(2)",
    sections=[
        ReportSectionConfig(
            section_id="reporting_period",
            title="1. Reporting Period & Header Information",
            evidence_key="reporting_period",
            prompt_template_id="reporting_period_prompt",
            is_llm_generated=True
        ),
        ReportSectionConfig(
            section_id="narrative_summary",
            title="2. Narrative Summary and Analysis",
            evidence_key="narrative_summary",
            prompt_template_id="narrative_summary_prompt",
            is_llm_generated=True
        ),
        ReportSectionConfig(
            section_id="summary_analysis_of_cases",
            title="3. Summary Analysis of Cases",
            evidence_key="summary_analysis_of_cases",
            prompt_template_id="summary_analysis_prompt",
            is_llm_generated=True
        ),
        ReportSectionConfig(
            section_id="reaction_analysis",
            title="4. Reaction / Adverse Event Analysis",
            evidence_key="reaction_analysis",
            prompt_template_id="reaction_analysis_prompt",
            is_llm_generated=True
        ),
        ReportSectionConfig(
            section_id="serious_cases_and_alerts",
            title="5. Serious Cases / 15-Day Alert Reports",
            evidence_key="serious_cases_and_alerts",
            prompt_template_id="serious_cases_prompt",
            is_llm_generated=True
        ),
        ReportSectionConfig(
            section_id="trends_and_observations",
            title="6. Trends and Important Observations",
            evidence_key="trends_and_observations",
            prompt_template_id="trends_prompt",
            is_llm_generated=True
        ),
        ReportSectionConfig(
            section_id="history_of_actions",
            title="7. History of Safety Actions Taken",
            evidence_key="history_of_actions",
            prompt_template_id="history_of_actions_prompt",
            is_llm_generated=True
        ),
        ReportSectionConfig(
            section_id="case_index",
            title="8. Case Index / Individual Case Listing",
            evidence_key="case_index",
            prompt_template_id="case_index_prompt",
            is_llm_generated=True
        )
    ]
)


# Reusability Example: PSUR Report Configuration (ICH E2C(R2) / EMA GVP VII)
PSUR_CONFIG = ReportTypeConfig(
    report_type_id="psur",
    report_title="Periodic Safety Update Report (PSUR / PBRER)",
    regulatory_reference="ICH E2C(R2)",
    sections=[
        ReportSectionConfig(
            section_id="reporting_period",
            title="1. Executive Summary & Reporting Interval",
            evidence_key="reporting_period",
            prompt_template_id="reporting_period_prompt",
            is_llm_generated=True
        ),
        ReportSectionConfig(
            section_id="summary_analysis_of_cases",
            title="2. Summary Tabulations of Unsolicited Adverse Reactions",
            evidence_key="summary_analysis_of_cases",
            prompt_template_id="summary_analysis_prompt",
            is_llm_generated=True
        ),
        ReportSectionConfig(
            section_id="reaction_analysis",
            title="3. Signal and Risk Evaluation",
            evidence_key="reaction_analysis",
            prompt_template_id="reaction_analysis_prompt",
            is_llm_generated=True
        ),
        ReportSectionConfig(
            section_id="history_of_actions",
            title="4. Worldwide Marketing Authorization Status & Actions",
            evidence_key="history_of_actions",
            prompt_template_id="history_of_actions_prompt",
            is_llm_generated=True
        )
    ]
)


AVAILABLE_REPORT_CONFIGS: Dict[str, ReportTypeConfig] = {
    "pader": PADER_CONFIG,
    "psur": PSUR_CONFIG
}
