"""
Unit Tests for GenAR AI Safety Report Generator Components.
"""

import unittest
from pathlib import Path
from src.data_processor import ICSRDataProcessor
from src.evidence import EvidencePacketBuilder, GroundingVerifier
from src.config import PADER_CONFIG, PSUR_CONFIG
from src.prompts import PromptManager
from src.llm import LLMClient
from src.report_generator import ReportGenerator
from src.human_review import HumanReviewWorkflow
from src.evaluator import ReportEvaluator
from src.exporter import ReportExporter


class TestICSRDataProcessor(unittest.TestCase):
    """Tests for deterministic data processor."""

    @classmethod
    def setUpClass(cls):
        cls.data_path = "data/Bisoprolol_icsr_sample_1068rows.xlsx"
        cls.processor = ICSRDataProcessor(cls.data_path)
        cls.summary = cls.processor.build_full_analytics_summary()

    def test_case_counts(self):
        vol = self.summary["case_volume_and_seriousness"]
        self.assertEqual(vol["total_unique_cases"], 1024)
        self.assertEqual(vol["total_rows_in_dataset"], 1068)
        self.assertEqual(vol["serious_cases"], 1023)
        self.assertEqual(vol["non_serious_cases"], 1)

    def test_alert_counts(self):
        alerts = self.summary["alert_15_day_summary"]
        self.assertEqual(alerts["total_15_day_alerts"], 1023)
        self.assertEqual(alerts["fatal_alerts"], 67)

    def test_demographics(self):
        demo = self.summary["demographics"]
        self.assertIn("Elderly (75+)", demo["age_groups"])
        self.assertEqual(demo["age_groups"]["Elderly (75+)"]["count"], 408)

    def test_top_reactions(self):
        rx = self.summary["adverse_reactions"]
        top_pt = rx["top_preferred_terms"][0]
        self.assertEqual(top_pt["preferred_term"], "Acute kidney injury")
        self.assertEqual(top_pt["occurrences"], 81)


class TestEvidenceAndGrounding(unittest.TestCase):
    """Tests for evidence builder and grounding verifier."""

    @classmethod
    def setUpClass(cls):
        cls.processor = ICSRDataProcessor("data/Bisoprolol_icsr_sample_1068rows.xlsx")
        cls.summary = cls.processor.build_full_analytics_summary()
        cls.builder = EvidencePacketBuilder(cls.summary)
        cls.verifier = GroundingVerifier(cls.summary)

    def test_evidence_packets(self):
        packets = self.builder.build_all_section_packets()
        self.assertIn("reporting_period", packets)
        self.assertIn("narrative_summary", packets)
        self.assertEqual(packets["narrative_summary"]["total_cases"], 1024)

    def test_grounding_verification(self):
        valid_text = "During the reporting period, 1024 unique cases were received, of which 1023 were serious."
        res = self.verifier.verify_text_numerics(valid_text)
        self.assertTrue(res["is_grounded"])
        self.assertEqual(res["grounding_score"], 1.0)

        invalid_text = "During the reporting period, 9999 cases were received, of which 8888 were serious."
        res_inv = self.verifier.verify_text_numerics(invalid_text)
        self.assertFalse(res_inv["is_grounded"])
        self.assertIn("9999", res_inv["unverified_numbers"])


class TestReportGeneratorAndWorkflow(unittest.TestCase):
    """Tests for report generation, human review, evaluation, and export."""

    @classmethod
    def setUpClass(cls):
        cls.processor = ICSRDataProcessor("data/Bisoprolol_icsr_sample_1068rows.xlsx")
        cls.generator = ReportGenerator(cls.processor)
        cls.report = cls.generator.generate_report()

    def test_report_generation(self):
        self.assertEqual(len(self.report.sections), 8)
        self.assertGreaterEqual(self.report.overall_grounding_score, 0.85)

    def test_human_review_workflow(self):
        workflow = HumanReviewWorkflow(self.report, self.generator)
        summary = workflow.get_review_status_summary()
        self.assertEqual(summary["total_sections"], 8)

        workflow.approve_section("narrative_summary", "Looks accurate.")
        sec = workflow._get_section("narrative_summary")
        self.assertEqual(sec.status, "approved")

    def test_evaluator(self):
        evaluator = ReportEvaluator(self.report)
        res = evaluator.evaluate()
        self.assertGreaterEqual(res["composite_quality_score"], 0.8)
        self.assertTrue(res["passes_regulatory_audit"])

    def test_exporter(self):
        exporter = ReportExporter(self.report)
        md = exporter.export_markdown("output/test_report.md")
        self.assertTrue(Path(md).exists())


if __name__ == "__main__":
    unittest.main()
