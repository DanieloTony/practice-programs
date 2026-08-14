#!/usr/bin/env python3
"""
End-to-End Pipeline Execution Script for GenAR AI Safety Report Generator.
Executes data analysis, evidence packet generation, report synthesis, automated evaluation, and multi-format output export.
"""

import sys
import logging
import json
from pathlib import Path

from src.data_processor import ICSRDataProcessor
from src.config import PADER_CONFIG, PSUR_CONFIG
from src.prompts import PromptManager
from src.llm import LLMClient
from src.report_generator import ReportGenerator
from src.human_review import HumanReviewWorkflow
from src.evaluator import ReportEvaluator
from src.exporter import ReportExporter

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("PipelineRunner")


def run_pipeline(
    dataset_path: str = "data/Bisoprolol_icsr_sample_1068rows.xlsx",
    report_type: str = "pader",
    output_dir: str = "output"
) -> None:
    logger.info("==================================================")
    logger.info("Starting GenAR AI Regulatory Safety Report Pipeline")
    logger.info("==================================================")

    # 1. Deterministic Data Processing
    logger.info(f"Step 1: Loading & analyzing ICSR dataset from {dataset_path}...")
    processor = ICSRDataProcessor(dataset_path)
    summary = processor.build_full_analytics_summary()
    logger.info(f"Processed {summary['case_volume_and_seriousness']['total_unique_cases']} unique cases across {summary['case_volume_and_seriousness']['total_rows_in_dataset']} rows.")

    # Export analytics JSON
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    with open(out_path / "analytics_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # 2. Export Prompt Manifest
    logger.info("Step 2: Exporting section prompt templates to prompts/...")
    prompt_mgr = PromptManager()
    prompt_mgr.export_prompts_to_disk("prompts")

    # 3. Report Generation
    config = PADER_CONFIG if report_type.lower() == "pader" else PSUR_CONFIG
    logger.info(f"Step 3: Synthesizing {config.report_title} using LLM engine...")
    client = LLMClient()
    generator = ReportGenerator(processor, report_config=config, llm_client=client, prompt_manager=prompt_mgr)
    report = generator.generate_report()
    logger.info(f"Generated {len(report.sections)} report sections with overall grounding score of {report.overall_grounding_score * 100:.1f}%.")

    # 4. Human Review Simulation
    logger.info("Step 4: Running Human Review Workflow check...")
    workflow = HumanReviewWorkflow(report, generator)
    review_status = workflow.get_review_status_summary()
    logger.info(f"Human Review Summary: {review_status}")

    # 5. Automated Evaluation
    logger.info("Step 5: Executing Automated Report Evaluator at scale...")
    evaluator = ReportEvaluator(report)
    eval_res = evaluator.evaluate()
    logger.info(f"Evaluation Composite Score: {eval_res['composite_quality_score']} | Regulatory Audit Passed: {eval_res['passes_regulatory_audit']}")

    with open(out_path / "evaluation_report.json", "w", encoding="utf-8") as f:
        json.dump(eval_res, f, indent=2)

    # 6. Multi-Format Output Export
    logger.info("Step 6: Exporting final deliverables to output/...")
    exporter = ReportExporter(report)
    md_file = exporter.export_markdown(str(out_path / "report_output.md"))
    html_file = exporter.export_html(str(out_path / "report_output.html"))
    docx_file = exporter.export_docx(str(out_path / "report_output.docx"))

    # Also copy main report_output.md to root directory for easy evaluator access
    with open("report_output.md", "w", encoding="utf-8") as f:
        f.write(report.to_markdown())

    logger.info("==================================================")
    logger.info("Pipeline Execution Completed Successfully!")
    logger.info(f"Deliverables created:\n  - {md_file}\n  - {html_file}\n  - {docx_file}\n  - report_output.md (root)")
    logger.info("==================================================")


if __name__ == "__main__":
    dataset = sys.argv[1] if len(sys.argv) > 1 else "data/Bisoprolol_icsr_sample_1068rows.xlsx"
    run_pipeline(dataset)
