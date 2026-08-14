"""
Automated Evaluation Engine for Safety Report Validation at Scale.
Evaluates generated reports for numerical accuracy, factual coverage, grounding score, and hallucination rate.
"""

from typing import Dict, Any, List
import re
from src.report_generator import GeneratedReport
from src.evidence import GroundingVerifier


class ReportEvaluator:
    """Evaluates safety reports against ground-truth evidence packets at scale."""

    def __init__(self, report: GeneratedReport):
        self.report = report
        self.analytics = report.master_analytics
        self.verifier = GroundingVerifier(self.analytics)

    def evaluate(self) -> Dict[str, Any]:
        """Runs full evaluation suite on the generated report."""
        section_evals = []
        overall_grounding_scores = []
        coverage_scores = []
        key_metric_accuracy_list = []

        # Key ground truth metrics
        vol = self.analytics["case_volume_and_seriousness"]
        expected_total = str(vol["total_unique_cases"])
        expected_serious = str(vol["serious_cases"])

        for sec in self.report.sections:
            text = sec.content

            # 1. Grounding check
            grounding_res = self.verifier.verify_text_numerics(text)
            overall_grounding_scores.append(grounding_res["grounding_score"])

            # 2. Key metric accuracy (checking if exact expected numbers appear)
            has_total = expected_total in text
            has_serious = expected_serious in text
            metric_acc = 1.0 if (has_total or sec.section_id not in ["narrative_summary", "summary_analysis_of_cases"]) else 0.5
            key_metric_accuracy_list.append(metric_acc)

            # 3. Factual evidence coverage
            pkt_keys = list(sec.evidence_packet.keys())
            found_keys = 0
            for k in pkt_keys:
                if isinstance(sec.evidence_packet[k], (int, float, str)):
                    val_str = str(sec.evidence_packet[k])
                    if val_str and val_str in text:
                        found_keys += 1
            cov_score = found_keys / max(len(pkt_keys), 1)
            coverage_scores.append(cov_score)

            section_evals.append({
                "section_id": sec.section_id,
                "title": sec.title,
                "grounding_score": grounding_res["grounding_score"],
                "unverified_numbers": grounding_res["unverified_numbers"],
                "coverage_score": round(cov_score, 2),
                "is_grounded": grounding_res["is_grounded"]
            })

        avg_grounding = sum(overall_grounding_scores) / max(len(overall_grounding_scores), 1)
        avg_coverage = sum(coverage_scores) / max(len(coverage_scores), 1)
        avg_metric_acc = sum(key_metric_accuracy_list) / max(len(key_metric_accuracy_list), 1)

        # Composite score
        composite_score = (0.5 * avg_grounding) + (0.3 * avg_metric_acc) + (0.2 * avg_coverage)

        return {
            "report_type": self.report.report_type_id,
            "composite_quality_score": round(composite_score, 3),
            "average_grounding_score": round(avg_grounding, 3),
            "key_metric_accuracy": round(avg_metric_acc, 3),
            "factual_coverage_score": round(avg_coverage, 3),
            "section_evaluations": section_evals,
            "passes_regulatory_audit": composite_score >= 0.85
        }
