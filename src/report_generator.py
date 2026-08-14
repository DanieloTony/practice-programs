"""
Report Generation Orchestrator & Section Pipeline Engine.
Executes section dependencies, assembles evidence, invokes LLM, validates grounding, and compiles report document.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
import logging

from src.config import ReportTypeConfig, PADER_CONFIG
from src.data_processor import ICSRDataProcessor
from src.evidence import EvidencePacketBuilder, GroundingVerifier
from src.prompts import PromptManager, SYSTEM_PROMPT
from src.llm import LLMClient

logger = logging.getLogger(__name__)


@dataclass
class GeneratedSection:
    """Represents a generated section within a report."""
    section_id: str
    title: str
    content: str
    evidence_packet: Dict[str, Any]
    assembled_prompt: str
    grounding_result: Dict[str, Any]
    status: str = "generated"  # generated, approved, flagged, edited


@dataclass
class GeneratedReport:
    """Represents a complete generated report."""
    report_type_id: str
    report_title: str
    sections: List[GeneratedSection] = field(default_factory=list)
    overall_grounding_score: float = 1.0
    master_analytics: Dict[str, Any] = field(default_factory=dict)

    def to_markdown(self) -> str:
        """Compiles report sections into a single Markdown document."""
        md_lines = [
            f"# {self.report_title}",
            f"**Report Type:** {self.report_type_id.upper()} | **Overall Grounding Score:** {self.overall_grounding_score * 100:.1f}%\n",
            "---\n"
        ]

        for sec in self.sections:
            md_lines.append(f"## {sec.title}\n")
            md_lines.append(sec.content)
            md_lines.append("\n---\n")

        return "\n".join(md_lines)


class ReportGenerator:
    """Orchestrates end-to-end report generation pipeline."""

    def __init__(
        self,
        data_processor: ICSRDataProcessor,
        report_config: ReportTypeConfig = PADER_CONFIG,
        llm_client: Optional[LLMClient] = None,
        prompt_manager: Optional[PromptManager] = None
    ):
        self.processor = data_processor
        self.config = report_config
        self.llm_client = llm_client or LLMClient()
        self.prompt_manager = prompt_manager or PromptManager()

        self.master_analytics = self.processor.build_full_analytics_summary()
        self.evidence_builder = EvidencePacketBuilder(self.master_analytics)
        self.grounding_verifier = GroundingVerifier(self.master_analytics)

    def generate_report(self) -> GeneratedReport:
        """Executes pipeline to generate all report sections."""
        all_packets = self.evidence_builder.build_all_section_packets()
        generated_sections: List[GeneratedSection] = []
        grounding_scores: List[float] = []

        for sec_cfg in self.config.sections:
            logger.info(f"Generating section: {sec_cfg.section_id}")
            evidence_pkt = all_packets.get(sec_cfg.evidence_key, {})

            # Assemble prompt
            assembled_prompt = self.prompt_manager.assemble_prompt(sec_cfg.prompt_template_id, evidence_pkt)

            # Invoke LLM
            content = self.llm_client.generate(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=assembled_prompt,
                template_id=sec_cfg.prompt_template_id,
                evidence=evidence_pkt
            )

            # Verify grounding
            grounding_res = self.grounding_verifier.verify_text_numerics(content)
            grounding_scores.append(grounding_res["grounding_score"])

            gen_sec = GeneratedSection(
                section_id=sec_cfg.section_id,
                title=sec_cfg.title,
                content=content,
                evidence_packet=evidence_pkt,
                assembled_prompt=assembled_prompt,
                grounding_result=grounding_res,
                status="approved" if grounding_res["is_grounded"] else "flagged"
            )
            generated_sections.append(gen_sec)

        avg_score = sum(grounding_scores) / len(grounding_scores) if grounding_scores else 1.0

        return GeneratedReport(
            report_type_id=self.config.report_type_id,
            report_title=self.config.report_title,
            sections=generated_sections,
            overall_grounding_score=round(avg_score, 3),
            master_analytics=self.master_analytics
        )

    def regenerate_single_section(
        self,
        report: GeneratedReport,
        section_id: str,
        custom_instructions: str = ""
    ) -> GeneratedSection:
        """Regenerates a single specific section with optional human instructions."""
        all_packets = self.evidence_builder.build_all_section_packets()
        target_cfg = next((s for s in self.config.sections if s.section_id == section_id), None)

        if not target_cfg:
            raise ValueError(f"Section ID '{section_id}' not found in configuration.")

        evidence_pkt = all_packets.get(target_cfg.evidence_key, {})
        base_prompt = self.prompt_manager.assemble_prompt(target_cfg.prompt_template_id, evidence_pkt)

        if custom_instructions:
            assembled_prompt = f"{base_prompt}\n\nADDITIONAL HUMAN INSTRUCTIONS:\n{custom_instructions}"
        else:
            assembled_prompt = base_prompt

        content = self.llm_client.generate(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=assembled_prompt,
            template_id=target_cfg.prompt_template_id,
            evidence=evidence_pkt
        )

        grounding_res = self.grounding_verifier.verify_text_numerics(content)

        updated_sec = GeneratedSection(
            section_id=target_cfg.section_id,
            title=target_cfg.title,
            content=content,
            evidence_packet=evidence_pkt,
            assembled_prompt=assembled_prompt,
            grounding_result=grounding_res,
            status="approved" if grounding_res["is_grounded"] else "flagged"
        )

        # Replace section in report
        for i, s in enumerate(report.sections):
            if s.section_id == section_id:
                report.sections[i] = updated_sec
                break

        return updated_sec
