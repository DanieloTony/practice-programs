"""
Evidence Packet Builder & Grounding Verifier.
Prepares scoped, section-specific factual evidence packets for LLM prompts,
and provides verification utilities to ensure LLM generated text is strictly grounded in data.
"""

import re
from typing import Dict, Any, List, Set


class EvidencePacketBuilder:
    """Extracts scoped factual evidence packets per report section."""

    def __init__(self, master_analytics: Dict[str, Any]):
        self.analytics = master_analytics

    def get_section_1_reporting_period_evidence(self) -> Dict[str, Any]:
        """Evidence packet for Header / Reporting Period section."""
        return {
            "product": self.analytics["product_name"],
            "application_number": self.analytics["application_number"],
            "reporting_period": self.analytics["reporting_period"],
            "report_type": "Periodic Adverse Drug Experience Report (PADER)",
            "regulatory_reference": "21 CFR 314.80(c)(2)"
        }

    def get_section_2_narrative_summary_evidence(self) -> Dict[str, Any]:
        """Evidence packet for Narrative Summary and Analysis section."""
        vol = self.analytics["case_volume_and_seriousness"]
        alerts = self.analytics["alert_15_day_summary"]
        rx = self.analytics["adverse_reactions"]
        demo = self.analytics["demographics"]
        trends = self.analytics["temporal_trends"]

        top_3_rx = [item["preferred_term"] for item in rx["top_preferred_terms"][:3]]

        return {
            "reporting_period": self.analytics["reporting_period"],
            "total_cases": vol["total_unique_cases"],
            "serious_cases": vol["serious_cases"],
            "serious_percentage": vol["serious_percentage"],
            "non_serious_cases": vol["non_serious_cases"],
            "expedited_15_day_alert_cases": alerts["total_15_day_alerts"],
            "top_3_reactions": top_3_rx,
            "most_common_age_group": max(demo["age_groups"].items(), key=lambda x: x[1]["count"])[0],
            "peak_month": trends["peak_month"],
            "grounding_constraints": [
                "Only state facts present in this evidence packet.",
                "Do NOT declare medical safety conclusions or signal confirmations unless backed by data.",
                "Distinguish clearly between observed numbers and analytical interpretation."
            ]
        }

    def get_section_3_summary_analysis_of_cases_evidence(self) -> Dict[str, Any]:
        """Evidence packet for Summary Analysis of Cases (Demographics & Seriousness)."""
        vol = self.analytics["case_volume_and_seriousness"]
        demo = self.analytics["demographics"]

        return {
            "case_volume": {
                "total_unique_cases": vol["total_unique_cases"],
                "serious_cases": vol["serious_cases"],
                "non_serious_cases": vol["non_serious_cases"]
            },
            "seriousness_criteria": vol["seriousness_criteria_breakdown"],
            "demographics": {
                "age_groups": demo["age_groups"],
                "sex_distribution": demo["sex_distribution"],
                "top_5_countries": dict(list(demo["country_distribution"].items())[:5])
            }
        }

    def get_section_4_reaction_analysis_evidence(self) -> Dict[str, Any]:
        """Evidence packet for Reaction / Adverse Event Analysis."""
        rx = self.analytics["adverse_reactions"]
        outcomes = self.analytics["outcomes"]

        return {
            "total_reactions_recorded": rx["total_reported_reactions"],
            "unique_preferred_terms": rx["unique_preferred_terms_count"],
            "top_10_reactions_overall": rx["top_preferred_terms"][:10],
            "top_10_serious_reactions": rx["top_serious_preferred_terms"][:10],
            "outcomes_breakdown": outcomes["outcomes_breakdown"]
        }

    def get_section_5_serious_cases_and_alerts_evidence(self) -> Dict[str, Any]:
        """Evidence packet for Serious Cases / 15-Day Alerts."""
        alerts = self.analytics["alert_15_day_summary"]
        vol = self.analytics["case_volume_and_seriousness"]

        return {
            "15_day_alert_total": alerts["total_15_day_alerts"],
            "fatal_alerts": alerts["fatal_alerts"],
            "non_fatal_alerts": alerts["non_fatal_alerts"],
            "alert_percentage_of_total": alerts["percentage_of_total_cases"],
            "seriousness_criteria_counts": vol["seriousness_criteria_breakdown"],
            "reporting_source_note": "All alert cases in this dataset originated from spontaneous pharmacovigilance reports."
        }

    def get_section_6_trends_evidence(self) -> Dict[str, Any]:
        """Evidence packet for Trends and Important Observations."""
        trends = self.analytics["temporal_trends"]
        demo = self.analytics["demographics"]
        rx = self.analytics["adverse_reactions"]

        return {
            "monthly_case_volume": trends["monthly_case_counts"],
            "peak_month": trends["peak_month"],
            "lowest_month": trends["lowest_month"],
            "dominant_age_demographic": max(demo["age_groups"].items(), key=lambda x: x[1]["count"]),
            "top_reported_reaction": rx["top_preferred_terms"][0] if rx["top_preferred_terms"] else None
        }

    def get_section_7_history_of_actions_evidence(self) -> Dict[str, Any]:
        """Evidence packet for History of Actions."""
        return self.analytics["history_of_actions"]

    def get_section_8_case_index_evidence(self) -> Dict[str, Any]:
        """Evidence packet for Case Index / Listing."""
        return {
            "case_sample_count": len(self.analytics["case_index_sample"]),
            "sample_cases": self.analytics["case_index_sample"]
        }

    def build_all_section_packets(self) -> Dict[str, Dict[str, Any]]:
        """Returns map of all section names to their respective evidence packets."""
        return {
            "reporting_period": self.get_section_1_reporting_period_evidence(),
            "narrative_summary": self.get_section_2_narrative_summary_evidence(),
            "summary_analysis_of_cases": self.get_section_3_summary_analysis_of_cases_evidence(),
            "reaction_analysis": self.get_section_4_reaction_analysis_evidence(),
            "serious_cases_and_alerts": self.get_section_5_serious_cases_and_alerts_evidence(),
            "trends_and_observations": self.get_section_6_trends_evidence(),
            "history_of_actions": self.get_section_7_history_of_actions_evidence(),
            "case_index": self.get_section_8_case_index_evidence()
        }


class GroundingVerifier:
    """Verifies generated report text against evidence facts to detect hallucinations or numerical mismatches."""

    def __init__(self, master_analytics: Dict[str, Any]):
        self.analytics = master_analytics
        self.allowed_numbers: Set[str] = set()
        self._extract_ground_truth_numbers(self.analytics)

    def _extract_ground_truth_numbers(self, obj: Any) -> None:
        """Recursively extracts all numerical tokens from master analytics dictionary."""
        if isinstance(obj, dict):
            for v in obj.values():
                self._extract_ground_truth_numbers(v)
        elif isinstance(obj, list):
            for item in obj:
                self._extract_ground_truth_numbers(item)
        elif isinstance(obj, (int, float)):
            s = str(obj)
            self.allowed_numbers.add(s)
            if isinstance(obj, float):
                self.allowed_numbers.add(f"{obj:.1f}")
                self.allowed_numbers.add(f"{obj:.2f}")
                self.allowed_numbers.add(str(int(obj)))
        elif isinstance(obj, str):
            for num in re.findall(r"\b\d+(?:\.\d+)?\b", obj):
                self.allowed_numbers.add(num)

    def verify_text_numerics(self, text: str) -> Dict[str, Any]:
        """Extracts numbers from text and verifies if they match ground truth evidence."""
        found_numbers = re.findall(r"\b\d+(?:\.\d+)?\b", text)
        unverified_numbers = []

        # Ignored standard regulatory/structural constants (years, section headers, regulation numbers, age bounds)
        ignored_constants = {
            "2024", "2025", "2026", "314", "80", "314.80", "1", "2", "3", "4", "5", "6", "7", "8",
            "10", "15", "18", "21", "65", "74", "75", "100", "100.0", "0", "0.0", "1.0", "2.0", "3.0", "4.0", "5.0",
            "1.1", "1.2", "3.1", "3.2", "3.3", "4.1", "4.2", "4.3", "6.1", "6.2", "7.1", "8.1"
        }

        for num in found_numbers:
            if num in ignored_constants:
                continue
            if num not in self.allowed_numbers:
                unverified_numbers.append(num)

        unverified_unique = list(set(unverified_numbers))
        is_grounded = len(unverified_unique) == 0
        score = 1.0 - (len(unverified_unique) / max(len(set(found_numbers)), 1))

        return {
            "is_grounded": is_grounded,
            "grounding_score": round(max(0.0, score), 2),
            "found_numbers_count": len(found_numbers),
            "unverified_numbers": unverified_unique
        }
