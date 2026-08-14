"""
Human-in-the-Loop Review Workflow Engine.
Provides an audit mechanism allowing expert review, flagging, manual editing, and targeted regeneration.
"""

from typing import Dict, Any, List, Optional
import logging
from src.report_generator import GeneratedReport, GeneratedSection, ReportGenerator

logger = logging.getLogger(__name__)


class HumanReviewWorkflow:
    """Manages human review, audit logs, section approvals, edits, and targeted section regenerations."""

    def __init__(self, report: GeneratedReport, generator: Optional[ReportGenerator] = None):
        self.report = report
        self.generator = generator
        self.audit_trail: List[Dict[str, Any]] = []

    def get_review_status_summary(self) -> Dict[str, Any]:
        """Returns summary counts of section review statuses."""
        statuses = [s.status for s in self.report.sections]
        return {
            "total_sections": len(self.report.sections),
            "approved": statuses.count("approved"),
            "flagged": statuses.count("flagged"),
            "edited": statuses.count("edited"),
            "overall_grounding_score": self.report.overall_grounding_score
        }

    def approve_section(self, section_id: str, reviewer_notes: str = "") -> None:
        """Marks a section as approved by human reviewer."""
        sec = self._get_section(section_id)
        sec.status = "approved"
        self._record_audit(section_id, "approved", reviewer_notes)

    def flag_section(self, section_id: str, reason: str) -> None:
        """Flags a section for human attention or correction."""
        sec = self._get_section(section_id)
        sec.status = "flagged"
        self._record_audit(section_id, "flagged", reason)

    def edit_section_content(self, section_id: str, new_content: str, editor_notes: str = "") -> None:
        """Allows manual editing of section text by expert reviewer."""
        sec = self._get_section(section_id)
        old_len = len(sec.content)
        sec.content = new_content
        sec.status = "edited"
        self._record_audit(section_id, "edited", f"Manual edit ({old_len} -> {len(new_content)} chars). Notes: {editor_notes}")

    def regenerate_section(self, section_id: str, custom_instructions: str = "") -> GeneratedSection:
        """Triggers targeted regeneration of a section using the generator."""
        if not self.generator:
            raise ValueError("ReportGenerator instance is required for section regeneration.")

        updated_sec = self.generator.regenerate_single_section(
            report=self.report,
            section_id=section_id,
            custom_instructions=custom_instructions
        )
        self._record_audit(section_id, "regenerated", f"Custom instructions: '{custom_instructions}'")
        return updated_sec

    def _get_section(self, section_id: str) -> GeneratedSection:
        for sec in self.report.sections:
            if sec.section_id == section_id:
                return sec
        raise KeyError(f"Section ID '{section_id}' not found in report.")

    def _record_audit(self, section_id: str, action: str, details: str) -> None:
        self.audit_trail.append({
            "section_id": section_id,
            "action": action,
            "details": details
        })
